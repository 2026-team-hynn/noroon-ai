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
from app.core.config import (
    settings,
)
class HousingCleanedDatasetService:

    DATASET_CODE = DatasetCode.HOUSING
    DATA_VERSION = settings.DATA_VERSION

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
            aggregation_method=(
                AggregationMethod.COUNT
                if metric_key.endswith("_count")
                else AggregationMethod.MODE
            ),
            normalization_method=NormalizationMethod.NONE,
            data_version=cls.DATA_VERSION,
        )

    @classmethod
    def save_region_metrics(
        cls,
        db: Session,
        region_code: str,
        metrics: dict[str, float],
    ) -> None:

        for metric_key, metric_value in metrics.items():

            cls.save_metric(
                db=db,
                region_code=region_code,
                metric_key=metric_key,
                metric_value=metric_value,
            )
