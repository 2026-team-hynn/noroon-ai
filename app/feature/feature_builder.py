from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.constants.metric import MetricKey
from app.feature.feature_normalizer import FeatureNormalizer
from app.models.cleaned_dataset_value import (
    CleanedDatasetValue,
)


class FeatureBuilder:
    """
    cleaned_dataset_value를 기반으로
    Region Feature를 생성한다.

    Basic Score 대상:
        - Noise
        - Safety
        - Convenience
        - Education
        - Traffic

    제외:
        - Housing
        - Population

    Score 계산 원칙:
        - 각 Metric은 자신의 최신 data_version을 사용한다.
        - per_area metric이 존재하는 경우 per_area 사용
        - 각 metric score는 0~100
        - Category Score는 해당 Category의 Metric Score 평균
        - Base Score는 5개 Category Score의 평균

    Version 정책:
        - cleaned_dataset_value.data_version:
          원본 데이터셋의 실제 버전

        - RegionFeature.feature_version:
          여러 데이터셋을 조합해 생성한
          Feature Snapshot 버전
    """

    def __init__(self):
        self.normalizer = FeatureNormalizer()

    def build(
        self,
        db: Session,
    ) -> list[dict]:

        region_codes = (
            db.query(
                CleanedDatasetValue.region_code
            )
            .distinct()
            .all()
        )

        features = []

        for (
            region_code,
        ) in region_codes:

            noise_score = (
                self._calculate_noise_score(
                    db=db,
                    region_code=region_code,
                )
            )

            safety_score = (
                self._calculate_safety_score(
                    db=db,
                    region_code=region_code,
                )
            )

            convenience_score = (
                self._calculate_convenience_score(
                    db=db,
                    region_code=region_code,
                )
            )

            education_score = (
                self._calculate_education_score(
                    db=db,
                    region_code=region_code,
                )
            )

            traffic_score = (
                self._calculate_traffic_score(
                    db=db,
                    region_code=region_code,
                )
            )

            base_score = (
                self._calculate_base_score(
                    noise_score=noise_score,
                    safety_score=safety_score,
                    convenience_score=convenience_score,
                    education_score=education_score,
                    traffic_score=traffic_score,
                )
            )

            features.append(
                {
                    "region_code": region_code,
                    "noise_score": noise_score,
                    "safety_score": safety_score,
                    "convenience_score": (
                        convenience_score
                    ),
                    "education_score": education_score,
                    "traffic_score": traffic_score,
                    "base_score": base_score,
                }
            )

        return features

    # ==================================================
    # Noise
    # ==================================================

    def _calculate_noise_score(
        self,
        db: Session,
        region_code: str,
    ) -> Decimal:

        metrics = [
            MetricKey.NOISE_COMPLAINT_COUNT,
            MetricKey.NOISE_CONSTRUCTION_SITE_COUNT,
        ]

        return self._calculate_category_score(
            db=db,
            region_code=region_code,
            metric_keys=metrics,
        )

    # ==================================================
    # Safety
    # ==================================================

    def _calculate_safety_score(
        self,
        db: Session,
        region_code: str,
    ) -> Decimal:

        metrics = [
            MetricKey.FLOOD_EVENT_COUNT,
            MetricKey.CCTV_COUNT_PER_AREA,
        ]

        return self._calculate_category_score(
            db=db,
            region_code=region_code,
            metric_keys=metrics,
        )

    # ==================================================
    # Convenience
    # ==================================================

    def _calculate_convenience_score(
        self,
        db: Session,
        region_code: str,
    ) -> Decimal:

        metrics = [
            MetricKey.RESTAURANT_COUNT_PER_AREA,
            MetricKey.CONVENIENCE_FACILITY_COUNT_PER_AREA,
            MetricKey.MEDICAL_FACILITY_COUNT_PER_AREA,
            MetricKey.EDUCATION_LEISURE_FACILITY_COUNT_PER_AREA,
        ]

        return self._calculate_category_score(
            db=db,
            region_code=region_code,
            metric_keys=metrics,
        )

    # ==================================================
    # Education
    # ==================================================

    def _calculate_education_score(
        self,
        db: Session,
        region_code: str,
    ) -> Decimal:

        metrics = [
            MetricKey.ELEMENTARY_SCHOOL_COUNT,
            MetricKey.MIDDLE_SCHOOL_COUNT,
            MetricKey.HIGH_SCHOOL_COUNT,
        ]

        return self._calculate_category_score(
            db=db,
            region_code=region_code,
            metric_keys=metrics,
        )

    # ==================================================
    # Traffic
    # ==================================================

    def _calculate_traffic_score(
        self,
        db: Session,
        region_code: str,
    ) -> Decimal:

        metrics = [
            MetricKey.BUS_MORNING_PASSENGER,
            MetricKey.BUS_EVENING_PASSENGER,
        ]

        return self._calculate_category_score(
            db=db,
            region_code=region_code,
            metric_keys=metrics,
        )

    # ==================================================
    # Category Score
    # ==================================================

    def _calculate_category_score(
        self,
        db: Session,
        region_code: str,
        metric_keys: list[str],
    ) -> Decimal:

        scores: list[Decimal] = []

        for metric_key in metric_keys:

            item = (
                db.query(
                    CleanedDatasetValue
                )
                .filter(
                    CleanedDatasetValue.region_code
                    == region_code,
                    CleanedDatasetValue.metric_key
                    == metric_key,
                )
                .order_by(
                    CleanedDatasetValue.data_version.desc()
                )
                .first()
            )

            if (
                item is None
                or item.metric_value is None
            ):
                continue

            scores.append(
                self._get_metric_score(
                    db=db,
                    item=item,
                )
            )

        if not scores:
            return Decimal("0.00")

        score = (
            sum(scores)
            / Decimal(len(scores))
        )

        return score.quantize(
            Decimal("0.01")
        )

    # ==================================================
    # Metric Score
    # ==================================================

    def _get_metric_score(
        self,
        db: Session,
        item: CleanedDatasetValue,
    ) -> Decimal:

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
                == item.metric_key,
                CleanedDatasetValue.data_version
                == item.data_version,
            )
            .one()
        )

        return self.normalizer.normalize(
            metric_key=item.metric_key,
            value=item.metric_value,
            min_value=min_value,
            max_value=max_value,
        )

    # ==================================================
    # Overall / Base Score
    # ==================================================

    def _calculate_base_score(
        self,
        noise_score: Decimal,
        safety_score: Decimal,
        convenience_score: Decimal,
        education_score: Decimal,
        traffic_score: Decimal,
    ) -> Decimal:

        scores = [
            noise_score,
            safety_score,
            convenience_score,
            education_score,
            traffic_score,
        ]

        score = (
            sum(scores)
            / Decimal(len(scores))
        )

        return score.quantize(
            Decimal("0.01")
        )