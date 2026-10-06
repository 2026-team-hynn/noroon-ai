import argparse
from pathlib import Path

from app.core.database import SessionLocal
from app.services.subway_accessibility_service import SubwayAccessibilityService


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="법정동-지하철 snapshot으로 지하철 접근성 metric을 생성합니다."
    )
    parser.add_argument(
        "--snapshot-path",
        type=Path,
        required=True,
    )
    return parser.parse_args()


def run(snapshot_path: Path) -> dict[str, object]:
    db = SessionLocal()
    try:
        result = SubwayAccessibilityService().build(
            db=db,
            snapshot_path=snapshot_path,
        )
        db.commit()
        return result
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def main() -> None:
    args = parse_args()
    result = run(args.snapshot_path)
    print("===== subway accessibility metric =====")
    for key, value in result.items():
        print(f"{key}={value}")
    print("=======================================")


if __name__ == "__main__":
    main()
