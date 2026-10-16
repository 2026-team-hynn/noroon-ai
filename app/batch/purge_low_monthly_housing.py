import argparse

from sqlalchemy import Integer
from sqlalchemy import cast

from app.batch.collect_housing_history import build_month_range
from app.core.config import settings
from app.core.constants.dataset import DatasetCode
from app.core.constants.metric import MetricKey
from app.core.database import SessionLocal
from app.models.raw_dataset_value import RawDatasetValue


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="최소 월세 미만의 원천 주거 거래를 삭제합니다.",
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="지정하지 않으면 삭제 대상 건수만 출력합니다.",
    )
    parser.add_argument(
        "--expected-count",
        type=int,
        default=None,
        help="삭제 대상 건수가 다르면 실행을 중단합니다.",
    )
    return parser.parse_args()


def _target_query(db):
    monthly_rent = cast(
        RawDatasetValue.extra_payload["monthly_rent"].as_string(),
        Integer,
    )
    deal_ymd = RawDatasetValue.extra_payload["deal_ymd"].as_string()
    return db.query(RawDatasetValue).filter(
        RawDatasetValue.dataset_code == DatasetCode.HOUSING,
        RawDatasetValue.metric_key == MetricKey.HOUSING_MONTHLY_RENT,
        deal_ymd.in_(build_month_range(settings.HOUSING_DEAL_YMD)),
        monthly_rent > 0,
        monthly_rent < settings.HOUSING_MIN_MONTHLY_RENT,
    )


def main() -> None:
    args = parse_args()
    db = SessionLocal()
    try:
        target_count = _target_query(db).count()
        print(
            "low_monthly_housing "
            f"period={build_month_range(settings.HOUSING_DEAL_YMD)[0]}"
            f"~{settings.HOUSING_DEAL_YMD} "
            f"minimum={settings.HOUSING_MIN_MONTHLY_RENT} "
            f"target_count={target_count}"
        )
        if args.expected_count is not None and target_count != args.expected_count:
            raise RuntimeError(
                "삭제 대상 건수가 예상과 다릅니다: "
                f"expected={args.expected_count}, actual={target_count}"
            )
        if not args.execute:
            print("dry_run=true")
            return

        deleted_count = _target_query(db).delete(synchronize_session=False)
        remaining_count = _target_query(db).count()
        if deleted_count != target_count or remaining_count != 0:
            raise RuntimeError(
                "삭제 검증에 실패했습니다: "
                f"target={target_count}, deleted={deleted_count}, "
                f"remaining={remaining_count}"
            )
        db.commit()
        print(
            f"deleted_count={deleted_count} remaining_count={remaining_count}"
        )
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
