from datetime import datetime

from sqlalchemy.orm import Session

from app.models.raw_dataset_value import (
    RawDatasetValue,
)


class RawDatasetRepository:

    model = RawDatasetValue

    @staticmethod
    def count_by_dataset_and_period(
        db: Session,
        dataset_code: str,
        metric_key: str,
        period_key: str,
        period_value: str,
    ) -> int:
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
        payload[period_key] = str(period_value)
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
    def find_housing_by_deal_ymd(
        db: Session,
        deal_ymd: str,
    ) -> list[RawDatasetValue]:

        rows = (
            db.query(RawDatasetValue)
            .filter(
                RawDatasetValue.dataset_code
                == "housing",
            )
            .all()
        )

        result = []

        for row in rows:

            payload = (
                row.extra_payload
                or {}
            )

            if payload.get(
                "deal_ymd"
            ) == deal_ymd:

                result.append(row)

        return result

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
    def delete(
        db: Session,
        entity: RawDatasetValue,
    ) -> None:

        db.delete(entity)

    @staticmethod
    def find_housing_values_by_region(
        db: Session,
        region_code: str,
        housing_type: str,
        data_version: str,
    ) -> list[float]:

        rows = (
            db.query(RawDatasetValue)
            .filter(
                RawDatasetValue.dataset_code
                == "housing",
                RawDatasetValue.region_code
                == region_code,
                RawDatasetValue.metric_key
                == "housing_monthly_cost",
                RawDatasetValue.data_version
                == data_version,
            )
            .all()
        )

        values = []

        for row in rows:

            payload = (
                row.extra_payload
                or {}
            )

            if (
                payload.get("housing_type")
                == housing_type
            ):

                if row.metric_value is not None:

                    values.append(
                        float(
                            row.metric_value
                        )
                    )

        return values

    @staticmethod
    def find_housing_values_seoul(
        db: Session,
        housing_type: str,
        data_version: str,
    ) -> list[float]:

        rows = (
            db.query(RawDatasetValue)
            .filter(
                RawDatasetValue.dataset_code
                == "housing",
                RawDatasetValue.metric_key
                == "housing_monthly_cost",
                RawDatasetValue.data_version
                == data_version,
            )
            .all()
        )

        values = []

        for row in rows:

            payload = (
                row.extra_payload
                or {}
            )

            if (
                payload.get("housing_type")
                == housing_type
            ):

                if row.metric_value is not None:

                    values.append(
                        float(
                            row.metric_value
                        )
                    )

        return values

    @staticmethod
    def find_housing_values_by_region_deal_ymds(
        db: Session,
        region_code: str,
        housing_type: str,
        deal_ymds: tuple[str, ...],
    ) -> list[float]:

        rows = (
            db.query(RawDatasetValue)
            .filter(
                RawDatasetValue.dataset_code
                == "housing",
                RawDatasetValue.region_code
                == region_code,
                RawDatasetValue.metric_key
                == "housing_monthly_cost",
            )
            .all()
        )

        target_ymds = set(
            deal_ymds
        )

        values = []

        for row in rows:

            payload = (
                row.extra_payload
                or {}
            )

            if payload.get(
                "housing_type"
            ) != housing_type:
                continue

            if payload.get(
                "deal_ymd"
            ) not in target_ymds:
                continue

            if row.metric_value is not None:

                values.append(
                    float(
                        row.metric_value
                    )
                )

        return values

    @staticmethod
    def find_housing_values_seoul_deal_ymds(
        db: Session,
        housing_type: str,
        deal_ymds: tuple[str, ...],
    ) -> list[float]:

        rows = (
            db.query(RawDatasetValue)
            .filter(
                RawDatasetValue.dataset_code
                == "housing",
                RawDatasetValue.metric_key
                == "housing_monthly_cost",
            )
            .all()
        )

        target_ymds = set(
            deal_ymds
        )

        values = []

        for row in rows:

            payload = (
                row.extra_payload
                or {}
            )

            if payload.get(
                "housing_type"
            ) != housing_type:
                continue

            if payload.get(
                "deal_ymd"
            ) not in target_ymds:
                continue

            if row.metric_value is not None:

                values.append(
                    float(
                        row.metric_value
                    )
                )

        return values
    
    @staticmethod
    def find_housing_values_by_region_deal_ymds(
        db: Session,
        region_code: str,
        housing_type: str,
        deal_ymds: tuple[str, ...],
    ) -> list[float]:

        rows = (
            db.query(RawDatasetValue)
            .filter(
                RawDatasetValue.dataset_code
                == "housing",
                RawDatasetValue.region_code
                == region_code,
                RawDatasetValue.metric_key
                == "housing_monthly_cost",
            )
            .all()
        )

        target_ymds = set(
            deal_ymds
        )

        values = []

        for row in rows:

            payload = (
                row.extra_payload
                or {}
            )

            if payload.get(
                "housing_type"
            ) != housing_type:
                continue

            if payload.get(
                "deal_ymd"
            ) not in target_ymds:
                continue

            if row.metric_value is not None:

                values.append(
                    float(
                        row.metric_value
                    )
                )

        return values

    @staticmethod
    def find_housing_values_seoul_deal_ymds(
        db: Session,
        housing_type: str,
        deal_ymds: tuple[str, ...],
    ) -> list[float]:

        rows = (
            db.query(RawDatasetValue)
            .filter(
                RawDatasetValue.dataset_code
                == "housing",
                RawDatasetValue.metric_key
                == "housing_monthly_cost",
            )
            .all()
        )

        target_ymds = set(
            deal_ymds
        )

        values = []

        for row in rows:

            payload = (
                row.extra_payload
                or {}
            )

            if payload.get(
                "housing_type"
            ) != housing_type:
                continue

            if payload.get(
                "deal_ymd"
            ) not in target_ymds:
                continue

            if row.metric_value is not None:

                values.append(
                    float(
                        row.metric_value
                    )
                )

        return values
