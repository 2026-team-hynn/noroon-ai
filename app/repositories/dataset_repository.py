from sqlalchemy.orm import Session

from app.models.cleaned_dataset_value import (
    CleanedDatasetValue,
)


class DatasetRepository:

    @staticmethod
    def upsert_metric(
        db: Session,
        dataset_code: str,
        region_code: str,
        metric_key: str,
        metric_value: float,
        aggregation_method: str,
        normalization_method: str | None,
        data_version: str,
    ) -> None:

        existing = (
            db.query(CleanedDatasetValue)
            .filter(
                CleanedDatasetValue.dataset_code == dataset_code,
                CleanedDatasetValue.region_code == region_code,
                CleanedDatasetValue.metric_key == metric_key,
                CleanedDatasetValue.data_version == data_version,
            )
            .first()
        )

        if existing:
            existing.metric_value = metric_value
            existing.aggregation_method = aggregation_method
            existing.normalization_method = normalization_method
            return

        db.add(
            CleanedDatasetValue(
                dataset_code=dataset_code,
                region_code=region_code,
                metric_key=metric_key,
                metric_value=metric_value,
                aggregation_method=aggregation_method,
                normalization_method=normalization_method,
                data_version=data_version,
            )
        )
        
        db.flush()

    @staticmethod
    def delete_metrics_by_dataset_and_version(
        db: Session,
        dataset_code: str,
        data_version: str,
    ) -> int:

        deleted_count = (
            db.query(CleanedDatasetValue)
            .filter(
                CleanedDatasetValue.dataset_code
                == dataset_code,
                CleanedDatasetValue.data_version
                == data_version,
            )
            .delete(
                synchronize_session=False
            )
        )

        db.flush()

        return deleted_count