from sqlalchemy.orm import Session

from app.repositories.dataset_repository import (
    DatasetRepository,
)


class HousingCleanedDatasetService:

    DATASET_CODE = "housing"
    DATA_VERSION = "2025"

    @classmethod
    def save_metric(
        cls,
        db: Session,
        region_code: str,
        metric_key: str,
        metric_value: float,
    ) -> None:

        DatasetRepository.upsert_metric(
            db=db,
            dataset_code=cls.DATASET_CODE,
            region_code=region_code,
            metric_key=metric_key,
            metric_value=metric_value,
            aggregation_method="mode",
            normalization_method=None,
            data_version=cls.DATA_VERSION,
        )

    @classmethod
    def save_region_metrics(
        cls,
        db: Session,
        region_code: str,
        officetel_mode: float,
        rowhouse_mode: float,
        apartment_mode: float,
        housing_cost: float,
    ) -> None:

        metrics = {
            "officetel_mode": officetel_mode,
            "rowhouse_mode": rowhouse_mode,
            "apartment_mode": apartment_mode,
            "housing_cost": housing_cost,
        }

        for metric_key, metric_value in metrics.items():

            cls.save_metric(
                db=db,
                region_code=region_code,
                metric_key=metric_key,
                metric_value=metric_value,
            )