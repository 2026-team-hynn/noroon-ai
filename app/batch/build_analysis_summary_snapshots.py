import argparse
import hashlib
import json
from copy import deepcopy
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import as_completed

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.region_analysis_summary_snapshot import (
    RegionAnalysisSummarySnapshot,
)
from app.models.region_metric_percentile_snapshot import (
    RegionMetricPercentileSnapshot,
)
from app.repositories.analysis_summary_snapshot_repository import (
    AnalysisSummarySnapshotRepository,
)
from app.services.analysis_summary_snapshot_service import (
    AnalysisSummarySnapshotBuilder,
    AnalysisSummarySnapshotService,
)
from app.services.gemini_summary_service import GeminiSummaryService


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="법정동별 5개 카테고리 AI 요약 snapshot을 생성합니다."
    )
    parser.add_argument(
        "--snapshot-version",
        default=settings.SUMMARY_SNAPSHOT_VERSION,
    )
    parser.add_argument(
        "--calculation-version",
        default=f"{settings.FEATURE_VERSION}-percentile-v3",
    )
    parser.add_argument("--region-code", default=None)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--missing-only", action="store_true")
    parser.add_argument("--invalid-only", action="store_true")
    parser.add_argument("--copy-from-version", default=None)
    parser.add_argument("--repair-grammar", action="store_true")
    parser.add_argument("--activate", action="store_true")
    return parser.parse_args()


def build_one(
    region_code: str,
    snapshot_version: str,
) -> None:
    db = SessionLocal()
    try:
        values = AnalysisSummarySnapshotBuilder().build(
            db=db,
            region_code=region_code,
            snapshot_version=snapshot_version,
            rag_version=settings.SUMMARY_RAG_VERSION,
            prompt_version=settings.SUMMARY_PROMPT_VERSION,
        )
        AnalysisSummarySnapshotRepository().replace_snapshot(db, values)
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def copy_missing_snapshots(
    db: Session,
    source_version: str,
    target_version: str,
    region_codes: list[str],
) -> int:
    if source_version == target_version:
        raise ValueError("복제 원본과 대상 snapshot 버전은 달라야 합니다.")
    source_rows = (
        db.query(RegionAnalysisSummarySnapshot)
        .filter(
            RegionAnalysisSummarySnapshot.snapshot_version == source_version,
            RegionAnalysisSummarySnapshot.status == "active",
            RegionAnalysisSummarySnapshot.region_code.in_(region_codes),
        )
        .all()
    )
    if len(source_rows) != len(region_codes):
        raise ValueError("복제할 활성 snapshot이 일부 지역에 없습니다.")
    existing_codes = {
        code
        for (code,) in db.query(RegionAnalysisSummarySnapshot.region_code)
        .filter(
            RegionAnalysisSummarySnapshot.snapshot_version == target_version,
            RegionAnalysisSummarySnapshot.region_code.in_(region_codes),
        )
        .all()
    }
    repository = AnalysisSummarySnapshotRepository()
    copied = 0
    for source in source_rows:
        if source.region_code in existing_codes:
            continue
        repository.replace_snapshot(
            db,
            {
                "region_code": source.region_code,
                "snapshot_version": target_version,
                "calculation_version": source.calculation_version,
                "feature_version": source.feature_version,
                "rag_version": source.rag_version,
                "prompt_version": source.prompt_version,
                "model_name": source.model_name,
                "summaries_json": deepcopy(source.summaries_json),
                "content_hash": source.content_hash,
                "data_warning": source.data_warning,
                "status": "building",
            },
        )
        copied += 1
    db.commit()
    return copied


def repair_snapshot_grammar(db: Session, snapshot_version: str) -> int:
    rows = (
        db.query(RegionAnalysisSummarySnapshot)
        .filter(
            RegionAnalysisSummarySnapshot.snapshot_version == snapshot_version
        )
        .all()
    )
    generator = GeminiSummaryService()
    repaired_count = 0
    for row in rows:
        summaries = deepcopy(row.summaries_json)
        changed = (
            row.rag_version != settings.SUMMARY_RAG_VERSION
            or row.prompt_version != settings.SUMMARY_PROMPT_VERSION
        )
        payload = generator._build_payload(
            db=db,
            region_codes=[row.region_code],
        )
        region_payload = payload["regions"][0]
        for category_key, item in summaries.items():
            if category_key == "demographics":
                metric_states = AnalysisSummarySnapshotBuilder._metric_states(
                    region_payload,
                    category_key,
                )
                state = (
                    metric_states[0]
                    if metric_states
                    else {
                        "level": "average",
                        "comparison_percentile": 50.0,
                    }
                )
                updated = {
                    "summary": GeminiSummaryService.compose_demographics_summary(
                        [metric["phrase"] for metric in metric_states]
                    ),
                    "level": state["level"],
                    "comparison_percentile": state["comparison_percentile"],
                    "sentence_key": f"demographics_{state['level']}",
                    "metric_states": metric_states,
                    "mentioned_metrics": [
                        metric["metric_key"] for metric in metric_states
                    ],
                }
                if any(item.get(key) != value for key, value in updated.items()):
                    item.update(updated)
                    changed = True
            else:
                metric_states = AnalysisSummarySnapshotBuilder._metric_states(
                    region_payload,
                    category_key,
                )
                metrics_by_key = {
                    metric["metric_key"]: metric
                    for metric in region_payload["metrics"]
                    if metric["category_key"] == category_key
                }
                selected_metrics = [
                    metrics_by_key[metric_key]
                    for metric_key in item.get("mentioned_metrics", [])
                    if metric_key in metrics_by_key
                ]
                updated = {
                    "summary": GeminiSummaryService.compose_category_summary(
                        category_key,
                        selected_metrics,
                    ),
                    "metric_states": metric_states,
                }
                if any(item.get(key) != value for key, value in updated.items()):
                    item.update(updated)
                    changed = True
            summary = item.get("summary", "")
            repaired = GeminiSummaryService.repair_summary_grammar(
                summary,
                metric_phrases=[
                    state.get("phrase", "")
                    for state in item.get("metric_states", [])
                ],
            )
            if repaired != summary:
                item["summary"] = repaired
                changed = True
        if changed:
            source = {
                "calculation_version": payload["calculation_version"],
                "region": region_payload,
                "rag_version": settings.SUMMARY_RAG_VERSION,
                "prompt_version": settings.SUMMARY_PROMPT_VERSION,
            }
            row.summaries_json = summaries
            row.rag_version = settings.SUMMARY_RAG_VERSION
            row.prompt_version = settings.SUMMARY_PROMPT_VERSION
            row.content_hash = hashlib.sha256(
                json.dumps(
                    source,
                    ensure_ascii=False,
                    sort_keys=True,
                ).encode("utf-8")
            ).hexdigest()
            row.status = "building"
            repaired_count += 1
    db.commit()
    return repaired_count


def run(
    snapshot_version: str,
    calculation_version: str,
    region_code: str | None = None,
    workers: int = 1,
    missing_only: bool = False,
    invalid_only: bool = False,
    copy_from_version: str | None = None,
    repair_grammar: bool = False,
    activate: bool = False,
) -> dict:
    if region_code is not None and activate:
        raise ValueError("단일 지역 생성에서는 snapshot 버전을 활성화할 수 없습니다.")
    if workers < 1:
        raise ValueError("workers는 1 이상이어야 합니다.")
    if missing_only and invalid_only:
        raise ValueError("missing-only와 invalid-only는 함께 사용할 수 없습니다.")

    db = SessionLocal()
    repository = AnalysisSummarySnapshotRepository()
    service = AnalysisSummarySnapshotService()
    generated = 0
    copied = 0
    repaired = 0
    failures: list[dict[str, str]] = []

    try:
        active_count = (
            db.query(RegionAnalysisSummarySnapshot)
            .filter(
                RegionAnalysisSummarySnapshot.snapshot_version == snapshot_version,
                RegionAnalysisSummarySnapshot.status == "active",
            )
            .count()
        )
        if active_count:
            raise ValueError(
                "활성 snapshot 버전은 덮어쓸 수 없습니다. 새 버전을 지정하세요."
            )

        query = (
            db.query(RegionMetricPercentileSnapshot.region_code)
            .filter(
                RegionMetricPercentileSnapshot.calculation_version
                == calculation_version
            )
            .distinct()
            .order_by(RegionMetricPercentileSnapshot.region_code)
        )
        if region_code is not None:
            query = query.filter(
                RegionMetricPercentileSnapshot.region_code == region_code
            )
        all_region_codes = [code for (code,) in query.all()]
        if not all_region_codes:
            raise ValueError("snapshot을 생성할 법정동을 찾을 수 없습니다.")
        expected_count = len(all_region_codes)
        region_codes = all_region_codes
        if copy_from_version is not None:
            copied = copy_missing_snapshots(
                db=db,
                source_version=copy_from_version,
                target_version=snapshot_version,
                region_codes=all_region_codes,
            )
        if repair_grammar:
            repaired = repair_snapshot_grammar(db, snapshot_version)
        if missing_only:
            existing_codes = {
                code
                for (code,) in db.query(
                    RegionAnalysisSummarySnapshot.region_code
                )
                .filter(
                    RegionAnalysisSummarySnapshot.snapshot_version
                    == snapshot_version,
                    RegionAnalysisSummarySnapshot.region_code.in_(all_region_codes),
                )
                .all()
            }
            region_codes = [
                code for code in all_region_codes if code not in existing_codes
            ]
        elif invalid_only:
            target_rows = (
                db.query(RegionAnalysisSummarySnapshot)
                .filter(
                    RegionAnalysisSummarySnapshot.snapshot_version
                    == snapshot_version,
                    RegionAnalysisSummarySnapshot.region_code.in_(all_region_codes),
                )
                .all()
            )
            invalid_codes = {
                row.region_code
                for row in target_rows
                if service.validate_snapshot(row)
            }
            region_codes = [
                code for code in all_region_codes if code in invalid_codes
            ]

        db.close()

        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = {
                executor.submit(build_one, code, snapshot_version): code
                for code in region_codes
            }
            for future in as_completed(futures):
                code = futures[future]
                try:
                    future.result()
                    generated += 1
                    print(f"generated={code}", flush=True)
                except Exception as exc:
                    failures.append(
                        {
                            "region_code": code,
                            "error": str(exc),
                        }
                    )
                    print(f"failed={code} error={exc}", flush=True)

        db = SessionLocal()

        rows_query = db.query(RegionAnalysisSummarySnapshot).filter(
            RegionAnalysisSummarySnapshot.snapshot_version == snapshot_version
        )
        if region_code is not None:
            rows_query = rows_query.filter(
                RegionAnalysisSummarySnapshot.region_code == region_code
            )
        rows = rows_query.all()
        validation_errors = {
            row.region_code: errors
            for row in rows
            if (errors := service.validate_snapshot(row))
        }
        complete = len(rows) == expected_count and not failures
        if complete and not validation_errors:
            (
                db.query(RegionAnalysisSummarySnapshot)
                .filter(
                    RegionAnalysisSummarySnapshot.snapshot_version
                    == snapshot_version,
                    RegionAnalysisSummarySnapshot.status == "building",
                )
                .update(
                    {RegionAnalysisSummarySnapshot.status: "validated"},
                    synchronize_session=False,
                )
            )
            if activate:
                repository.activate_version(db, snapshot_version)
            db.commit()

        return {
            "snapshot_version": snapshot_version,
            "expected": expected_count,
            "attempted": len(region_codes),
            "copied": copied,
            "repaired": repaired,
            "generated": generated,
            "stored": len(rows),
            "failures": failures,
            "validation_errors": validation_errors,
            "activated": activate and complete and not validation_errors,
        }
    finally:
        db.close()


def main() -> None:
    args = parse_args()
    print(
        run(
            snapshot_version=args.snapshot_version,
            calculation_version=args.calculation_version,
            region_code=args.region_code,
            workers=args.workers,
            missing_only=args.missing_only,
            invalid_only=args.invalid_only,
            copy_from_version=args.copy_from_version,
            repair_grammar=args.repair_grammar,
            activate=args.activate,
        )
    )


if __name__ == "__main__":
    main()
