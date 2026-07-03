from sqlalchemy.orm import Session

from app.models.cleaned_dataset_value import (
    CleanedDatasetValue,
)
from app.repositories.dataset_repository import (
    DatasetRepository,
)


class HousingCleanedDatasetService:
    DATASET_CODE = "housing_cost"
    DATA_VERSION = "2025"

    @classmethod
    def save_metric(
        cls,
        db: Session,
        region_code: str,
        metric_key: str,
        metric_value: float,
    ) -> None:

        existing = DatasetRepository.find_metric(
            db=db,
            dataset_code=cls.DATASET_CODE,
            region_code=region_code,
            metric_key=metric_key,
            data_version=cls.DATA_VERSION,
        )

        if existing:
            existing.metric_value = metric_value
            return

        DatasetRepository.save(
            db=db,
            dataset=CleanedDatasetValue(
                dataset_code=cls.DATASET_CODE,
                region_code=region_code,
                metric_key=metric_key,
                metric_value=metric_value,
                aggregation_method="mode",
                normalization_method=None,
                data_version=cls.DATA_VERSION,
            ),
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

        cls.save_metric(
            db=db,
            region_code=region_code,
            metric_key="officetel_mode",
            metric_value=officetel_mode,
        )

        cls.save_metric(
            db=db,
            region_code=region_code,
            metric_key="rowhouse_mode",
            metric_value=rowhouse_mode,
        )

        cls.save_metric(
            db=db,
            region_code=region_code,
            metric_key="apartment_mode",
            metric_value=apartment_mode,
        )

        cls.save_metric(
            db=db,
            region_code=region_code,
            metric_key="housing_cost",
            metric_value=housing_cost,
        )