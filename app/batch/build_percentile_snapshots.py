import argparse

from app.core.config import settings
from app.core.database import SessionLocal
from app.services.percentile_service import PercentileService


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="동별 metric/category 백분위를 저장합니다."
    )
    parser.add_argument(
        "--feature-version",
        default=settings.FEATURE_VERSION,
    )
    parser.add_argument(
        "--calculation-version",
        default=None,
    )
    return parser.parse_args()


def run(
    feature_version: str,
    calculation_version: str | None = None,
) -> None:
    db = SessionLocal()

    try:
        resolved_calculation_version = (
            calculation_version or f"{feature_version}-percentile-v5"
        )
        result = PercentileService().build(
            db=db,
            feature_version=feature_version,
            calculation_version=resolved_calculation_version,
        )
        print("===== percentile snapshots =====")
        print(result)
        print("================================")
    finally:
        db.close()


def main() -> None:
    args = parse_args()
    run(
        feature_version=args.feature_version,
        calculation_version=args.calculation_version,
    )


if __name__ == "__main__":
    main()
