from sqlalchemy.orm import Session

from app.repositories.dataset_repository import (
    DatasetRepository,
)

from app.core.constants.dataset import (
    DatasetCode,
)

from app.core.constants.aggregation import (
    AggregationMethod,
)

from app.core.constants.normalization import (
    NormalizationMethod,
)


class TrafficCleanedDatasetService:

    DATASET_CODE = DatasetCode.TRAFFIC

    @classmethod
    def save_metric(
        cls,
        db: Session,
        region_code: str,
        metric_key: str,
        metric_value: float,
        data_version: str,
    ) -> None:

        DatasetRepository.upsert_metric(
            db=db,
            dataset_code=cls.DATASET_CODE,
            region_code=region_code,
            metric_key=metric_key,
            metric_value=metric_value,
            aggregation_method=AggregationMethod.AVERAGE,
            normalization_method=NormalizationMethod.NONE,
            data_version=data_version,
        )

    @classmethod
    def save_region_metrics(
        cls,
        db: Session,
        region_code: str,
        metrics: dict[str, float],
        data_version: str,
    ) -> None:

        for metric_key, metric_value in metrics.items():

            cls.save_metric(
                db=db,
                region_code=region_code,
                metric_key=metric_key,
                metric_value=metric_value,
                data_version=data_version,
            )