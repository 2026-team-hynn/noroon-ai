from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models.raw_dataset_value import RawDatasetValue


class RawDatasetRepository:

    @staticmethod
    def count_by_dataset_and_date(
        db: Session,
        dataset_code: str,
        metric_key: str,
        collected_date: str,
    ) -> int:
        rows = (
            db.query(RawDatasetValue)
            .filter(
                RawDatasetValue.dataset_code == dataset_code,
                RawDatasetValue.metric_key == metric_key,
            )
            .all()
        )

        source_region_codes = set()

        for row in rows:
            if not row.extra_payload:
                continue

            if (
                str(
                    row.extra_payload.get("CRTR_DD", "")
                ).strip()
                != collected_date
            ):
                continue

            source_region_code = str(
                row.source_region_code or ""
            ).strip()

            if len(source_region_code) != 8:
                continue

            source_region_codes.add(
                source_region_code
            )

        return len(source_region_codes)

    @staticmethod
    def save_raw(
        db: Session,
        dataset_code: str,
        source_region_code: str,
        metric_key: str,
        metric_value: float | None,
        extra_payload: dict,
        collected_at: datetime,
    ) -> None:
        existing_rows = (
            db.query(RawDatasetValue)
            .filter(
                RawDatasetValue.dataset_code
                == dataset_code,
                RawDatasetValue.source_region_code
                == source_region_code,
                RawDatasetValue.metric_key
                == metric_key,
            )
            .all()
        )

        payload_date = str(
            extra_payload.get("CRTR_DD", "")
        ).strip()

        for row in existing_rows:
            existing_payload = (
                row.extra_payload or {}
            )

            existing_date = str(
                existing_payload.get("CRTR_DD", "")
            ).strip()

            if existing_date == payload_date:
                row.metric_value = metric_value
                row.extra_payload = extra_payload
                row.collected_at = collected_at
                return

        db.add(
            RawDatasetValue(
                dataset_code=dataset_code,
                source_region_code=source_region_code,
                metric_key=metric_key,
                metric_value=metric_value,
                extra_payload=extra_payload,
                collected_at=collected_at,
            )
        )

    @staticmethod
    def find_by_dataset_and_date(
        db: Session,
        dataset_code: str,
        metric_key: str,
        collected_date: str,
    ) -> list[RawDatasetValue]:
        rows = (
            db.query(RawDatasetValue)
            .filter(
                RawDatasetValue.dataset_code
                == dataset_code,
                RawDatasetValue.metric_key
                == metric_key,
            )
            .all()
        )

        return [
            row
            for row in rows
            if (
                row.extra_payload
                and str(
                    row.extra_payload.get(
                        "CRTR_DD",
                        "",
                    )
                ).strip()
                == collected_date
            )
        ]

    # --------------------------------------------------
    # 기간 기반 Raw Cache
    # --------------------------------------------------

    @staticmethod
    def count_by_dataset_and_period(
        db: Session,
        dataset_code: str,
        metric_key: str,
        period_key: str,
        period_value: str,
    ) -> int:
        rows = (
            db.query(RawDatasetValue)
            .filter(
                RawDatasetValue.dataset_code
                == dataset_code,
                RawDatasetValue.metric_key
                == metric_key,
            )
            .all()
        )

        source_region_codes = set()

        for row in rows:
            payload = row.extra_payload or {}

            value = str(
                payload.get(period_key, "")
            ).strip()

            if value != str(period_value).strip():
                continue

            source_region_code = str(
                row.source_region_code or ""
            ).strip()

            if source_region_code:
                source_region_codes.add(
                    source_region_code
                )

        return len(source_region_codes)

    @staticmethod
    def find_by_dataset_and_period(
        db: Session,
        dataset_code: str,
        metric_key: str,
        period_key: str,
        period_value: str,
    ) -> list[RawDatasetValue]:
        rows = (
            db.query(RawDatasetValue)
            .filter(
                RawDatasetValue.dataset_code
                == dataset_code,
                RawDatasetValue.metric_key
                == metric_key,
            )
            .all()
        )

        target_period = str(
            period_value
        ).strip()

        return [
            row
            for row in rows
            if (
                row.extra_payload
                and str(
                    row.extra_payload.get(
                        period_key,
                        "",
                    )
                ).strip()
                == target_period
            )
        ]

    @staticmethod
    def save_raw_with_period(
        db: Session,
        dataset_code: str,
        source_region_code: str,
        metric_key: str,
        metric_value: float | None,
        extra_payload: dict,
        period_key: str,
        period_value: str,
        collected_at: datetime,
    ) -> None:
        existing_rows = (
            db.query(RawDatasetValue)
            .filter(
                RawDatasetValue.dataset_code
                == dataset_code,
                RawDatasetValue.source_region_code
                == source_region_code,
                RawDatasetValue.metric_key
                == metric_key,
            )
            .all()
        )

        target_period = str(
            period_value
        ).strip()

        for row in existing_rows:
            existing_payload = (
                row.extra_payload or {}
            )

            existing_period = str(
                existing_payload.get(
                    period_key,
                    "",
                )
            ).strip()

            if existing_period != target_period:
                continue

            row.metric_value = metric_value
            row.extra_payload = extra_payload
            row.collected_at = collected_at

            return

        db.add(
            RawDatasetValue(
                dataset_code=dataset_code,
                source_region_code=source_region_code,
                metric_key=metric_key,
                metric_value=metric_value,
                extra_payload=extra_payload,
                collected_at=collected_at,
            )
        )

    @staticmethod
    def count_by_dataset_and_metric(
        db: Session,
        dataset_code: str,
        metric_key: str,
    ) -> int:
        return (
            db.query(RawDatasetValue)
            .filter(
                RawDatasetValue.dataset_code
                == dataset_code,
                RawDatasetValue.metric_key
                == metric_key,
            )
            .count()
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
                RawDatasetValue.dataset_code
                == dataset_code,
                RawDatasetValue.metric_key
                == metric_key,
            )
            .all()
        )

    @staticmethod
    def get_latest_collected_at(
        db: Session,
        dataset_code: str,
        metric_key: str,
    ) -> datetime | None:
        row = (
            db.query(RawDatasetValue)
            .filter(
                RawDatasetValue.dataset_code
                == dataset_code,
                RawDatasetValue.metric_key
                == metric_key,
            )
            .order_by(
                RawDatasetValue.collected_at.desc()
            )
            .first()
        )

        if row is None:
            return None

        return row.collected_at

    @staticmethod
    def is_fresh(
        db: Session,
        dataset_code: str,
        metric_key: str,
        refresh_days: int,
    ) -> bool:
        latest_collected_at = (
            RawDatasetRepository.get_latest_collected_at(
                db=db,
                dataset_code=dataset_code,
                metric_key=metric_key,
            )
        )

        if latest_collected_at is None:
            return False

        return (
            datetime.now()
            - latest_collected_at
        ) < timedelta(days=refresh_days)