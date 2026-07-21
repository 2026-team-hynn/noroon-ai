from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.cleaned_dataset_value import CleanedDatasetValue
from app.core.constants.metric import MetricKey


class FeatureBuilder:
    """
    cleaned_dataset_value를 기반으로
    Region Feature를 생성한다.
    """

    def build(
        self,
        db: Session,
        data_version: str,
    ) -> list[dict]:
        region_codes = (
            db.query(CleanedDatasetValue.region_code)
            .filter(
                CleanedDatasetValue.data_version == data_version,
            )
            .distinct()
            .all()
        )

        features = []

        for (region_code,) in region_codes:
            features.append(
                    {
                        "region_code": region_code,
                        "housing_score": self._calculate_housing_score(
                            db=db,
                            region_code=region_code,
                            data_version=data_version,
                        ),
                        "noise_score": Decimal("0"),
                        "safety_score": Decimal("0"),
                        "convenience_score": Decimal("0"),
                        "traffic_score": Decimal("0"),
                        "population_score": Decimal("0"),
                        "base_score": Decimal("0"),
                    }
                )

        return features
    
    def _calculate_housing_score(
        self,
        db: Session,
        region_code: str,
        data_version: str,
    ) -> Decimal:
        metrics = [
            MetricKey.OFFICETEL_MODE,
            MetricKey.ROWHOUSE_MODE,
            MetricKey.APARTMENT_MODE,
        ]

        values: list[Decimal] = []

        for metric in metrics:
            item = (
                db.query(CleanedDatasetValue)
                .filter(
                    CleanedDatasetValue.region_code == region_code,
                    CleanedDatasetValue.metric_key == metric,
                    CleanedDatasetValue.data_version == data_version,
                )
                .first()
            )

            if (
                item is not None
                and item.metric_value is not None
                and item.metric_value > 0
            ):
                values.append(item.metric_value)

        if not values:
            return Decimal("0")

        return sum(values) / Decimal(len(values))