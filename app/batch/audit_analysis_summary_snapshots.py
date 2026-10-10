import argparse

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.region_analysis_summary_snapshot import (
    RegionAnalysisSummarySnapshot,
)
from app.models.region_metric_percentile_snapshot import (
    RegionMetricPercentileSnapshot,
)
from app.services.analysis_summary_snapshot_service import (
    AnalysisSummarySnapshotService,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="법정동별 AI 요약 snapshot의 범위와 문장 규칙을 검사합니다."
    )
    parser.add_argument(
        "--snapshot-version",
        default=settings.SUMMARY_SNAPSHOT_VERSION,
    )
    parser.add_argument(
        "--calculation-version",
        default=f"{settings.FEATURE_VERSION}-percentile-v3",
    )
    return parser.parse_args()


def run(snapshot_version: str, calculation_version: str) -> dict:
    db = SessionLocal()
    try:
        expected = (
            db.query(RegionMetricPercentileSnapshot.region_code)
            .filter(
                RegionMetricPercentileSnapshot.calculation_version
                == calculation_version
            )
            .distinct()
            .count()
        )
        rows = (
            db.query(RegionAnalysisSummarySnapshot)
            .filter(
                RegionAnalysisSummarySnapshot.snapshot_version == snapshot_version
            )
            .all()
        )
        errors = {
            row.region_code: row_errors
            for row in rows
            if (row_errors := AnalysisSummarySnapshotService.validate_snapshot(row))
        }
        result = {
            "snapshot_version": snapshot_version,
            "expected_regions": expected,
            "stored_regions": len(rows),
            "missing_regions": expected - len(rows),
            "invalid_regions": len(errors),
            "errors": errors,
        }
        if result["missing_regions"] or result["invalid_regions"]:
            raise ValueError(result)
        return result
    finally:
        db.close()


def main() -> None:
    args = parse_args()
    print(run(args.snapshot_version, args.calculation_version))


if __name__ == "__main__":
    main()
