from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.batch.similarity.metric_normalizer import (
    MetricNormalizer,
)
from app.core.constants.metric import MetricKey
from app.models.cleaned_dataset_value import (
    CleanedDatasetValue,
)
from app.models.region_feature import RegionFeature


class FeatureVectorBuilder:
    """
    지역별 유사도 계산용 Feature Vector를 생성한다.

    Vector 구성:

    Basic Score
        - noise_score
        - safety_score
        - convenience_score
        - education_score
        - traffic_score

    Housing
        - officetel_mode
        - rowhouse_mode
        - apartment_mode

    Population
        - male_ratio
        - age_00_09_ratio
        - age_10_19_ratio
        - age_20_29_ratio
        - age_30_39_ratio
        - age_40_49_ratio
        - age_50_59_ratio
        - age_60_69_ratio
        - age_70_79_ratio
        - age_80_89_ratio
        - age_90_99_ratio
        - age_100_plus_ratio
    """

    def __init__(self):
        self.normalizer = MetricNormalizer()

    # ==================================================
    # 전체 Region Vector 생성
    # ==================================================

    def build_all(
        self,
        db: Session,
        feature_version: str,
        housing_data_version: str,
        population_data_version: str,
    ) -> dict[str, list[float]]:

        region_codes = (
            db.query(
                RegionFeature.region_code
            )
            .filter(
                RegionFeature.feature_version
                == feature_version,
            )
            .all()
        )

        vectors: dict[str, list[float]] = {}

        for (region_code,) in region_codes:

            vectors[region_code] = self.build(
                db=db,
                region_code=region_code,
                feature_version=feature_version,
                housing_data_version=(
                    housing_data_version
                ),
                population_data_version=(
                    population_data_version
                ),
            )

        return vectors

    # ==================================================
    # 단일 Region Vector 생성
    # ==================================================

    def build(
        self,
        db: Session,
        region_code: str,
        feature_version: str,
        housing_data_version: str,
        population_data_version: str,
    ) -> list[float]:

        feature = (
            db.query(RegionFeature)
            .filter(
                RegionFeature.region_code
                == region_code,
                RegionFeature.feature_version
                == feature_version,
            )
            .first()
        )

        if feature is None:
            raise ValueError(
                f"RegionFeature not found: "
                f"region_code={region_code}, "
                f"feature_version={feature_version}"
            )

        vector: list[float] = []

        # ==================================================
        # Basic Score
        # ==================================================

        vector.append(
            self.normalizer.normalize_score(
                feature.noise_score
            )
        )

        vector.append(
            self.normalizer.normalize_score(
                feature.safety_score
            )
        )

        vector.append(
            self.normalizer.normalize_score(
                feature.convenience_score
            )
        )

        vector.append(
            self.normalizer.normalize_score(
                feature.education_score
            )
        )

        vector.append(
            self.normalizer.normalize_score(
                feature.traffic_score
            )
        )

        # ==================================================
        # Housing
        # ==================================================

        housing_metrics = [
            MetricKey.OFFICETEL_MODE,
            MetricKey.ROWHOUSE_MODE,
            MetricKey.APARTMENT_MODE,
        ]

        for metric_key in housing_metrics:

            value = self._get_metric_value(
                db=db,
                region_code=region_code,
                metric_key=metric_key,
                data_version=housing_data_version,
            )

            min_value, max_value = (
                self._get_metric_min_max(
                    db=db,
                    metric_key=metric_key,
                    data_version=housing_data_version,
                )
            )

            vector.append(
                self.normalizer.normalize_min_max(
                    value=value,
                    min_value=min_value,
                    max_value=max_value,
                )
            )

        # ==================================================
        # Population
        # ==================================================

        population_total = (
            self._get_metric_value(
                db=db,
                region_code=region_code,
                metric_key=(
                    MetricKey.POPULATION_TOTAL
                ),
                data_version=population_data_version,
            )
        )

        population_male = (
            self._get_metric_value(
                db=db,
                region_code=region_code,
                metric_key=(
                    MetricKey.POPULATION_MALE
                ),
                data_version=population_data_version,
            )
        )

        male_ratio = (
            self._calculate_ratio(
                value=population_male,
                total=population_total,
            )
        )

        vector.append(
            self.normalizer.normalize_ratio(
                male_ratio
            )
        )

        age_metrics = [
            MetricKey.POPULATION_AGE_00_09,
            MetricKey.POPULATION_AGE_10_19,
            MetricKey.POPULATION_AGE_20_29,
            MetricKey.POPULATION_AGE_30_39,
            MetricKey.POPULATION_AGE_40_49,
            MetricKey.POPULATION_AGE_50_59,
            MetricKey.POPULATION_AGE_60_69,
            MetricKey.POPULATION_AGE_70_79,
            MetricKey.POPULATION_AGE_80_89,
            MetricKey.POPULATION_AGE_90_99,
            MetricKey.POPULATION_AGE_100_PLUS,
        ]

        for metric_key in age_metrics:

            value = self._get_metric_value(
                db=db,
                region_code=region_code,
                metric_key=metric_key,
                data_version=population_data_version,
            )

            ratio = (
                self._calculate_ratio(
                    value=value,
                    total=population_total,
                )
            )

            vector.append(
                self.normalizer.normalize_ratio(
                    ratio
                )
            )

        return vector

    # ==================================================
    # Metric Value
    # ==================================================

    def _get_metric_value(
        self,
        db: Session,
        region_code: str,
        metric_key: str,
        data_version: str,
    ) -> Decimal | None:

        item = (
            db.query(
                CleanedDatasetValue.metric_value
            )
            .filter(
                CleanedDatasetValue.region_code
                == region_code,
                CleanedDatasetValue.metric_key
                == metric_key,
                CleanedDatasetValue.data_version
                == data_version,
            )
            .first()
        )

        if item is None:
            return None

        return item[0]

    # ==================================================
    # Metric Min / Max
    # ==================================================

    def _get_metric_min_max(
        self,
        db: Session,
        metric_key: str,
        data_version: str,
    ) -> tuple[
        Decimal | None,
        Decimal | None,
    ]:

        min_value, max_value = (
            db.query(
                func.min(
                    CleanedDatasetValue.metric_value
                ),
                func.max(
                    CleanedDatasetValue.metric_value
                ),
            )
            .filter(
                CleanedDatasetValue.metric_key
                == metric_key,
                CleanedDatasetValue.data_version
                == data_version,
            )
            .one()
        )

        return (
            min_value,
            max_value,
        )

    # ==================================================
    # Ratio
    # ==================================================

    def _calculate_ratio(
        self,
        value: Decimal | None,
        total: Decimal | None,
    ) -> float:

        if value is None:
            return 0.0

        if total is None:
            return 0.0

        if total == 0:
            return 0.0

        return float(
            value / total
        )