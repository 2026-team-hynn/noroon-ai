import argparse
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import as_completed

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


def run(
    snapshot_version: str,
    calculation_version: str,
    region_code: str | None = None,
    workers: int = 1,
    missing_only: bool = False,
    activate: bool = False,
) -> dict:
    if region_code is not None and activate:
        raise ValueError("단일 지역 생성에서는 snapshot 버전을 활성화할 수 없습니다.")
    if workers < 1:
        raise ValueError("workers는 1 이상이어야 합니다.")

    db = SessionLocal()
    repository = AnalysisSummarySnapshotRepository()
    service = AnalysisSummarySnapshotService()
    generated = 0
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
            activate=args.activate,
        )
    )


if __name__ == "__main__":
    main()
