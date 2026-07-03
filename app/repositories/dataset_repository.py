from sqlalchemy.orm import Session

from app.models.cleaned_dataset_value import (
    CleanedDatasetValue,
)


class DatasetRepository:

    @staticmethod
    def find_metric(
        db: Session,
        dataset_code: str,
        region_code: str,
        metric_key: str,
        data_version: str,
    ) -> CleanedDatasetValue | None:

        return (
            db.query(CleanedDatasetValue)
            .filter(
                CleanedDatasetValue.dataset_code == dataset_code,
                CleanedDatasetValue.region_code == region_code,
                CleanedDatasetValue.metric_key == metric_key,
                CleanedDatasetValue.data_version == data_version,
            )
            .first()
        )

    @staticmethod
    def save(
        db: Session,
        dataset: CleanedDatasetValue,
    ) -> None:

        db.add(dataset)