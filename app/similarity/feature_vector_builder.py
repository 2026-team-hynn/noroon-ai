from collections import defaultdict
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.cleaned_dataset_value import CleanedDatasetValue
from app.similarity.metric_normalizer import MetricNormalizer
from app.core.constants.metric import MetricKey


SIMILARITY_METRICS = [
    MetricKey.OFFICETEL_MODE,
    MetricKey.ROWHOUSE_MODE,
    MetricKey.APARTMENT_MODE,

    MetricKey.NOISE_COMPLAINT_COUNT,
    MetricKey.NOISE_CONSTRUCTION_SITE_COUNT,

    MetricKey.RESTAURANT_COUNT,
    MetricKey.CONVENIENCE_FACILITY_COUNT,
    MetricKey.MEDICAL_FACILITY_COUNT,
    MetricKey.EDUCATION_LEISURE_FACILITY_COUNT,

    MetricKey.FLOOD_EVENT_COUNT,
    MetricKey.CCTV_COUNT,

    MetricKey.ELEMENTARY_SCHOOL_COUNT,
    MetricKey.MIDDLE_SCHOOL_COUNT,
    MetricKey.HIGH_SCHOOL_COUNT,
]


class FeatureVectorBuilder:
    """
    cleaned_dataset_value를 기반으로
    Region Feature Vector를 생성한다.
    """

    def build(
        self,
        db: Session,
        data_version: str,
    ) -> dict[str, list[float]]:

        vectors: dict[str, list[float]] = defaultdict(list)

        for metric in SIMILARITY_METRICS:

            metric_values = self._load_metric(
                db=db,
                metric_key=metric,
                data_version=data_version,
            )

            normalized = MetricNormalizer.normalize(
                metric_values
            )

            for region_code, value in normalized.items():
                vectors[region_code].append(value)

        return dict(vectors)

    def _load_metric(
        self,
        db: Session,
        metric_key: str,
        data_version: str,
    ) -> dict[str, Decimal]:
        """
        metric 조회
        """

        rows = (
            db.query(CleanedDatasetValue)
            .filter(
                CleanedDatasetValue.metric_key == metric_key,
                CleanedDatasetValue.data_version == data_version,
            )
            .all()
        )

        return {
            row.region_code: row.metric_value
            for row in rows
        }