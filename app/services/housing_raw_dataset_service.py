from datetime import datetime

from sqlalchemy.orm import Session

from app.core.constants.dataset import DatasetCode
from app.core.constants.metric import MetricKey
from app.repositories.raw_dataset_repository import (
    RawDatasetRepository,
)
from app.models.raw_dataset_value import RawDatasetValue
from app.core.config import settings


class HousingRawDatasetService:

    DATASET_CODE = DatasetCode.HOUSING

    @classmethod
    def replace_deal_data(
        cls,
        db: Session,
        rows: list[dict],
        data_version: str,
        deal_ymd: str,
    ) -> int:

        cls._delete_existing(
            db=db,
            deal_ymd=deal_ymd,
        )

        collected_at = datetime.now()
        entities = []

        for row in rows:

            region_code = row.get(
                "region_code"
            )

            if not region_code:
                continue

            monthly_rent = row.get("monthly_rent", 0) or 0
            deposit = row.get("deposit", 0) or 0
            is_jeonse = monthly_rent == 0
            if not is_jeonse and monthly_rent < settings.HOUSING_MIN_MONTHLY_RENT:
                continue
            metric_key = (
                MetricKey.HOUSING_JEONSE_DEPOSIT
                if is_jeonse
                else MetricKey.HOUSING_MONTHLY_RENT
            )
            metric_value = deposit if is_jeonse else monthly_rent

            if metric_value <= 0:
                continue

            extra_payload = {
                "housing_type": row.get(
                    "housing_type"
                ),
                "deposit": row.get(
                    "deposit",
                    0,
                ),
                "monthly_rent": row.get(
                    "monthly_rent",
                    0,
                ),
                "contract_type": (
                    "jeonse" if is_jeonse else "monthly"
                ),
                "contract_term": row.get(
                    "contract_term",
                    24,
                ),
                "deal_year": row.get(
                    "deal_year",
                    "",
                ),
                "deal_month": row.get(
                    "deal_month",
                    "",
                ),
                "deal_ymd": deal_ymd,
            }

            entities.append(
                {
                    "dataset_code": cls.DATASET_CODE,
                    "source_region_code": row.get("sgg_cd"),
                    "source_region_name": row.get("umd_nm"),
                    "region_code": region_code,
                    "metric_key": metric_key,
                    "metric_value": metric_value,
                    "data_version": data_version,
                    "extra_payload": extra_payload,
                    "collected_at": collected_at,
                }
            )

        if entities:
            db.bulk_insert_mappings(RawDatasetValue, entities)

        return len(entities)

    @classmethod
    def _delete_existing(
        cls,
        db: Session,
        deal_ymd: str,
    ) -> None:

        existing_rows = (
            RawDatasetRepository.find_housing_by_deal_ymd(
                db=db,
                deal_ymd=deal_ymd,
            )
        )

        for entity in existing_rows:

            RawDatasetRepository.delete(
                db=db,
                entity=entity,
            )

        db.flush()
