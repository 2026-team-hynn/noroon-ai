from sqlalchemy.orm import Session

from app.repositories.dataset_repository import (
    DatasetRepository,
)


class CommercialCleanedDatasetService:

    DATASET_CODE = "commercial"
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
            aggregation_method="count",
            normalization_method=None,
            data_version=cls.DATA_VERSION,
        )

    @classmethod
    def save_region_metrics(
        cls,
        db: Session,
        region_code: str,
        metrics: dict[str, int],
    ) -> None:

        for metric_key, metric_value in metrics.items():

            cls.save_metric(
                db=db,
                region_code=region_code,
                metric_key=metric_key,
                metric_value=metric_value,
            )