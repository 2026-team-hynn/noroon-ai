import argparse

from app.core.database import SessionLocal
from app.services.percentile_service import PercentileService


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="동별 metric/category 백분위를 저장합니다."
    )
    parser.add_argument("--feature-version", required=True)
    parser.add_argument(
        "--calculation-version",
        default=None,
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    db = SessionLocal()

    try:
        calculation_version = (
            args.calculation_version or f"{args.feature_version}-percentile-v1"
        )
        result = PercentileService().build(
            db=db,
            feature_version=args.feature_version,
            calculation_version=calculation_version,
        )
        print("===== percentile snapshots =====")
        print(result)
        print("================================")
    finally:
        db.close()


if __name__ == "__main__":
    main()
