from sqlalchemy.orm import Session

from app.repositories.dataset_repository import (
    DatasetRepository,
)

from app.core.constants.dataset import (
    DatasetCode,
)

from app.core.constants.metric import (
    MetricKey,
)

class HousingCleanedDatasetService:

    DATASET_CODE = DatasetCode.HOUSING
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
            MetricKey.OFFICETEL_MODE: officetel_mode,
            MetricKey.ROWHOUSE_MODE: rowhouse_mode,
            MetricKey.APARTMENT_MODE: apartment_mode,
            MetricKey.HOUSING_COST: housing_cost,
        }

        for metric_key, metric_value in metrics.items():

            cls.save_metric(
                db=db,
                region_code=region_code,
                metric_key=metric_key,
                metric_value=metric_value,
            )