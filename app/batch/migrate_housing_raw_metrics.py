from sqlalchemy import case, cast, Integer, Numeric

from app.core.constants.metric import MetricKey
from app.core.database import SessionLocal
from app.models.raw_dataset_value import RawDatasetValue


def main() -> None:
    db = SessionLocal()
    try:
        monthly_rent = cast(
            RawDatasetValue.extra_payload["monthly_rent"].as_string(),
            Integer,
        )
        deposit = cast(
            RawDatasetValue.extra_payload["deposit"].as_string(),
            Numeric(14, 4),
        )
        updated = (
            db.query(RawDatasetValue)
            .filter(
                RawDatasetValue.dataset_code == "housing",
                RawDatasetValue.metric_key == "housing_monthly_cost",
            )
            .update(
                {
                    RawDatasetValue.metric_key: case(
                        (monthly_rent == 0, MetricKey.HOUSING_JEONSE_DEPOSIT),
                        else_=MetricKey.HOUSING_MONTHLY_RENT,
                    ),
                    RawDatasetValue.metric_value: case(
                        (monthly_rent == 0, deposit),
                        else_=monthly_rent,
                    ),
                },
                synchronize_session=False,
            )
        )
        db.commit()
        print(f"migrated_raw_rows={updated}")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
