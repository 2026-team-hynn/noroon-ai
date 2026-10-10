import argparse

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
    parser.add_argument("--activate", action="store_true")
    return parser.parse_args()


def run(
    snapshot_version: str,
    calculation_version: str,
    region_code: str | None = None,
    activate: bool = False,
) -> dict:
    if region_code is not None and activate:
        raise ValueError("단일 지역 생성에서는 snapshot 버전을 활성화할 수 없습니다.")

    db = SessionLocal()
    builder = AnalysisSummarySnapshotBuilder()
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
        region_codes = [code for (code,) in query.all()]
        if not region_codes:
            raise ValueError("snapshot을 생성할 법정동을 찾을 수 없습니다.")

        for code in region_codes:
            try:
                values = builder.build(
                    db=db,
                    region_code=code,
                    snapshot_version=snapshot_version,
                    rag_version=settings.SUMMARY_RAG_VERSION,
                    prompt_version=settings.SUMMARY_PROMPT_VERSION,
                )
                repository.replace_snapshot(db, values)
                db.commit()
                generated += 1
                print(f"generated={code}", flush=True)
            except Exception as exc:
                db.rollback()
                failures.append(
                    {
                        "region_code": code,
                        "error": str(exc),
                    }
                )
                print(f"failed={code} error={exc}", flush=True)

        rows = (
            db.query(RegionAnalysisSummarySnapshot)
            .filter(
                RegionAnalysisSummarySnapshot.snapshot_version == snapshot_version
            )
            .all()
        )
        validation_errors = {
            row.region_code: errors
            for row in rows
            if (errors := service.validate_snapshot(row))
        }
        complete = len(rows) == len(region_codes) and not failures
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
            "expected": len(region_codes),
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
            activate=args.activate,
        )
    )


if __name__ == "__main__":
    main()
