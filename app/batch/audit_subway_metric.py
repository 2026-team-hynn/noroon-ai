import argparse
from decimal import Decimal

from sqlalchemy import func

from app.core.constants.metric import MetricKey
from app.core.database import SessionLocal
from app.models.cleaned_dataset_value import CleanedDatasetValue
from app.models.region import Region
from app.models.region_category_percentile_snapshot import (
    RegionCategoryPercentileSnapshot,
)
from app.models.region_feature import RegionFeature
from app.models.region_metric_percentile_snapshot import (
    RegionMetricPercentileSnapshot,
)
from app.models.region_score_snapshot import RegionScoreSnapshot


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="지하철 접근성 metric과 파생 snapshot의 누락·범위를 검사합니다."
    )
    parser.add_argument("--data-version", required=True)
    parser.add_argument("--feature-version", required=True)
    parser.add_argument("--model-version", required=True)
    parser.add_argument("--calculation-version", required=True)
    return parser.parse_args()


def _range_stats(query, column) -> tuple[int, Decimal, Decimal, int]:
    count, minimum, maximum = query.with_entities(
        func.count(),
        func.min(column),
        func.max(column),
    ).one()
    invalid_count = query.filter(
        (column.is_(None)) | (column < 0) | (column > 100)
    ).count()
    return int(count), Decimal(minimum), Decimal(maximum), int(invalid_count)


def run(
    data_version: str,
    feature_version: str,
    model_version: str,
    calculation_version: str,
) -> dict[str, tuple[int, Decimal, Decimal, int]]:
    db = SessionLocal()
    try:
        expected_count = (
            db.query(func.count(Region.region_code))
            .filter(Region.sido_code == "11")
            .scalar()
        )
        checks = {
            "subway_metric": _range_stats(
                db.query(CleanedDatasetValue).filter(
                    CleanedDatasetValue.metric_key
                    == MetricKey.SUBWAY_ACCESSIBILITY_SCORE,
                    CleanedDatasetValue.data_version == data_version,
                ),
                CleanedDatasetValue.metric_value,
            ),
            "region_feature_traffic": _range_stats(
                db.query(RegionFeature).filter(
                    RegionFeature.feature_version == feature_version,
                ),
                RegionFeature.traffic_score,
            ),
            "score_snapshot_traffic": _range_stats(
                db.query(RegionScoreSnapshot).filter(
                    RegionScoreSnapshot.feature_version == feature_version,
                    RegionScoreSnapshot.model_version == model_version,
                ),
                RegionScoreSnapshot.traffic_score,
            ),
            "subway_metric_percentile": _range_stats(
                db.query(RegionMetricPercentileSnapshot).filter(
                    RegionMetricPercentileSnapshot.metric_key
                    == MetricKey.SUBWAY_ACCESSIBILITY_SCORE,
                    RegionMetricPercentileSnapshot.data_version == data_version,
                    RegionMetricPercentileSnapshot.calculation_version
                    == calculation_version,
                ),
                RegionMetricPercentileSnapshot.top_percent,
            ),
            "traffic_category_percentile": _range_stats(
                db.query(RegionCategoryPercentileSnapshot).filter(
                    RegionCategoryPercentileSnapshot.category_key == "traffic",
                    RegionCategoryPercentileSnapshot.feature_version
                    == feature_version,
                    RegionCategoryPercentileSnapshot.calculation_version
                    == calculation_version,
                ),
                RegionCategoryPercentileSnapshot.top_percent,
            ),
        }
        failures = [
            name
            for name, (count, _, _, invalid_count) in checks.items()
            if count != expected_count or invalid_count != 0
        ]
        if failures:
            raise ValueError(
                "지하철 metric 범위 또는 누락 검사 실패: " + ", ".join(failures)
            )
        return checks
    finally:
        db.close()


def main() -> None:
    args = parse_args()
    checks = run(
        data_version=args.data_version,
        feature_version=args.feature_version,
        model_version=args.model_version,
        calculation_version=args.calculation_version,
    )
    print("===== subway metric audit =====")
    for name, (count, minimum, maximum, invalid_count) in checks.items():
        print(
            f"{name}: count={count} min={minimum} max={maximum} "
            f"invalid_count={invalid_count}"
        )
    print("===============================")


if __name__ == "__main__":
    main()
