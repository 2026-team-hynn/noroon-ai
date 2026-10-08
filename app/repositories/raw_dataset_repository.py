from datetime import datetime
from datetime import timedelta

from sqlalchemy.orm import Session

from app.models.raw_dataset_value import (
    RawDatasetValue,
)


class RawDatasetRepository:

    model = RawDatasetValue

    @staticmethod
    def create(
        db: Session,
        dataset_code: str,
        source_region_code: str | None,
        source_region_name: str | None,
        region_code: str | None,
        metric_key: str,
        metric_value: float | None,
        data_version: str | None,
        extra_payload: dict | None,
        collected_at: datetime | None,
    ) -> RawDatasetValue:

        entity = RawDatasetValue(
            dataset_code=dataset_code,
            source_region_code=source_region_code,
            source_region_name=source_region_name,
            region_code=region_code,
            metric_key=metric_key,
            metric_value=metric_value,
            data_version=data_version,
            extra_payload=extra_payload,
            collected_at=collected_at,
        )

        db.add(entity)
        db.flush()

        return entity

    @staticmethod
    def find_by_dataset_and_version(
        db: Session,
        dataset_code: str,
        data_version: str,
    ) -> list[RawDatasetValue]:

        return (
            db.query(RawDatasetValue)
            .filter(
                RawDatasetValue.dataset_code
                == dataset_code,
                RawDatasetValue.data_version
                == data_version,
            )
            .all()
        )

    @staticmethod
    def count_by_dataset_and_period(
        db: Session,
        dataset_code: str,
        metric_key: str,
        period_key: str,
        period_value: str,
    ) -> int:
        """Count cached raw rows for a period stored in the JSON payload."""

        return (
            db.query(RawDatasetValue)
            .filter(
                RawDatasetValue.dataset_code == dataset_code,
                RawDatasetValue.metric_key == metric_key,
                RawDatasetValue.extra_payload[period_key].as_string()
                == str(period_value),
            )
            .count()
        )

    @staticmethod
    def find_by_dataset_and_period(
        db: Session,
        dataset_code: str,
        metric_key: str,
        period_key: str,
        period_value: str,
    ) -> list[RawDatasetValue]:
        return (
            db.query(RawDatasetValue)
            .filter(
                RawDatasetValue.dataset_code == dataset_code,
                RawDatasetValue.metric_key == metric_key,
                RawDatasetValue.extra_payload[period_key].as_string()
                == str(period_value),
            )
            .all()
        )

    @classmethod
    def save_raw_with_period(
        cls,
        db: Session,
        dataset_code: str,
        source_region_code: str | None,
        metric_key: str,
        metric_value: float | None,
        extra_payload: dict | None,
        period_key: str,
        period_value: str,
        collected_at: datetime | None,
    ) -> RawDatasetValue:
        payload = dict(extra_payload or {})
        payload[period_key] = period_value

        return cls.create(
            db=db,
            dataset_code=dataset_code,
            source_region_code=source_region_code,
            source_region_name=None,
            region_code=None,
            metric_key=metric_key,
            metric_value=metric_value,
            data_version=str(period_value),
            extra_payload=payload,
            collected_at=collected_at,
        )

    @classmethod
    def save_raw(
        cls,
        db: Session,
        dataset_code: str,
        source_region_code: str | None,
        metric_key: str,
        metric_value: float | None,
        extra_payload: dict | None,
        collected_at: datetime | None,
    ) -> RawDatasetValue:
        return cls.create(
            db=db,
            dataset_code=dataset_code,
            source_region_code=source_region_code,
            source_region_name=None,
            region_code=None,
            metric_key=metric_key,
            metric_value=metric_value,
            data_version=None,
            extra_payload=extra_payload,
            collected_at=collected_at,
        )

    @staticmethod
    def find_by_dataset_and_metric(
        db: Session,
        dataset_code: str,
        metric_key: str,
    ) -> list[RawDatasetValue]:
        return (
            db.query(RawDatasetValue)
            .filter(
                RawDatasetValue.dataset_code == dataset_code,
                RawDatasetValue.metric_key == metric_key,
            )
            .all()
        )

    @staticmethod
    def count_by_dataset_and_date(
        db: Session,
        dataset_code: str,
        metric_key: str,
        collected_date: str,
    ) -> int:
        return (
            db.query(RawDatasetValue)
            .filter(
                RawDatasetValue.dataset_code == dataset_code,
                RawDatasetValue.metric_key == metric_key,
                RawDatasetValue.extra_payload["CRTR_DD"].as_string()
                == str(collected_date),
            )
            .count()
        )

    @staticmethod
    def find_by_dataset_and_date(
        db: Session,
        dataset_code: str,
        metric_key: str,
        collected_date: str,
    ) -> list[RawDatasetValue]:
        return (
            db.query(RawDatasetValue)
            .filter(
                RawDatasetValue.dataset_code == dataset_code,
                RawDatasetValue.metric_key == metric_key,
                RawDatasetValue.extra_payload["CRTR_DD"].as_string()
                == str(collected_date),
            )
            .all()
        )

    @staticmethod
    def is_fresh(
        db: Session,
        dataset_code: str,
        metric_key: str,
        refresh_days: int,
    ) -> bool:
        threshold = datetime.now() - timedelta(days=refresh_days)

        return (
            db.query(RawDatasetValue.id)
            .filter(
                RawDatasetValue.dataset_code == dataset_code,
                RawDatasetValue.metric_key == metric_key,
                RawDatasetValue.collected_at >= threshold,
            )
            .first()
            is not None
        )

    @staticmethod
    def find_housing_by_deal_ymd(
        db: Session,
        deal_ymd: str,
    ) -> list[RawDatasetValue]:

        return (
            db.query(RawDatasetValue)
            .filter(
                RawDatasetValue.dataset_code
                == "housing",
                RawDatasetValue.extra_payload["deal_ymd"].as_string()
                == deal_ymd,
            )
            .all()
        )

    @staticmethod
    def find_housing_by_deal_ymds(
        db: Session,
        deal_ymds: tuple[str, ...],
    ) -> list[RawDatasetValue]:

        rows = (
            db.query(RawDatasetValue)
            .filter(
                RawDatasetValue.dataset_code
                == "housing",
            )
            .all()
        )

        target_ymds = set(
            deal_ymds
        )

        result = []

        for row in rows:

            payload = (
                row.extra_payload
                or {}
            )

            deal_ymd = payload.get(
                "deal_ymd"
            )

            if deal_ymd in target_ymds:

                result.append(row)

        return result

    @staticmethod
    def find_housing_deal_ymds(db: Session) -> set[str]:
        rows = (
            db.query(
                RawDatasetValue.extra_payload["deal_ymd"].as_string()
            )
            .filter(RawDatasetValue.dataset_code == "housing")
            .distinct()
            .all()
        )
        return {row[0] for row in rows if row[0]}

    @staticmethod
    def delete(
        db: Session,
        entity: RawDatasetValue,
    ) -> None:

        db.delete(entity)
