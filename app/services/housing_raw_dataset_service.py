from datetime import datetime

from sqlalchemy.orm import Session

from app.core.constants.dataset import DatasetCode
from app.core.constants.metric import MetricKey
from app.repositories.raw_dataset_repository import (
    RawDatasetRepository,
)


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

        saved_count = 0
        collected_at = datetime.now()

        for row in rows:

            monthly_cost = row.get(
                "monthly_cost",
                0,
            )

            if monthly_cost is None:
                continue

            region_code = row.get(
                "region_code"
            )

            if not region_code:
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

            RawDatasetRepository.create(
                db=db,
                dataset_code=cls.DATASET_CODE,
                source_region_code=row.get(
                    "sgg_cd"
                ),
                source_region_name=row.get(
                    "umd_nm"
                ),
                region_code=region_code,
                metric_key=MetricKey.HOUSING_MONTHLY_COST,
                metric_value=monthly_cost,
                data_version=data_version,
                extra_payload=extra_payload,
                collected_at=collected_at,
            )

            saved_count += 1

        return saved_count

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