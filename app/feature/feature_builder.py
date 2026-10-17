from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.constants.metric_definition import (
    CATEGORY_METRIC_WEIGHTS,
)
from app.feature.feature_normalizer import FeatureNormalizer
from app.feature.traffic_score import TrafficScoreCalculator
from app.core.constants.metric import MetricKey
from app.models.cleaned_dataset_value import (
    CleanedDatasetValue,
)
from app.models.region import Region


class FeatureBuilder:
    """
    cleaned_dataset_value를 기반으로
    Region Feature를 생성한다.

    Basic Score 대상:
        - Noise
        - Safety
        - Convenience
        - Traffic

    제외:
        - Housing
        - Population

    Score 계산 원칙:
        - 각 Metric은 자신의 최신 data_version을 사용한다.
        - per_area metric이 존재하는 경우 per_area 사용
        - 각 metric score는 0~100
        - Category Score는 Metric별 가중 평균
        - Base Score는 4개 Category Score의 평균
        - Education은 Convenience의 교육·여가시설에 포함
        - Traffic은 다지점 지하철 접근성에서 버스 밀도에 따라 최대 10점 감점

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
            db.query(CleanedDatasetValue.region_code)
            .join(
                Region,
                Region.region_code == CleanedDatasetValue.region_code,
            )
            .filter(Region.sido_code == "11")
            .distinct()
            .all()
        )

        features = []
        bus_p50, bus_p90 = self._bus_density_percentiles(db)

        for (region_code,) in region_codes:
            noise_score = self._calculate_noise_score(
                db=db,
                region_code=region_code,
            )

            safety_score = self._calculate_safety_score(
                db=db,
                region_code=region_code,
            )

            convenience_score = self._calculate_convenience_score(
                db=db,
                region_code=region_code,
            )

            traffic_score = self._calculate_traffic_score(
                db=db,
                region_code=region_code,
                bus_p50=bus_p50,
                bus_p90=bus_p90,
            )

            base_score = self._calculate_base_score(
                noise_score=noise_score,
                safety_score=safety_score,
                convenience_score=convenience_score,
                traffic_score=traffic_score,
            )

            features.append(
                {
                    "region_code": region_code,
                    "noise_score": noise_score,
                    "safety_score": safety_score,
                    "convenience_score": (convenience_score),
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
        metrics = CATEGORY_METRIC_WEIGHTS["noise"]

        return self._calculate_category_score(
            db=db,
            region_code=region_code,
            metric_weights=metrics,
        )

    # ==================================================
    # Safety
    # ==================================================

    def _calculate_safety_score(
        self,
        db: Session,
        region_code: str,
    ) -> Decimal:
        metrics = CATEGORY_METRIC_WEIGHTS["safety"]

        return self._calculate_category_score(
            db=db,
            region_code=region_code,
            metric_weights=metrics,
        )

    # ==================================================
    # Convenience
    # ==================================================

    def _calculate_convenience_score(
        self,
        db: Session,
        region_code: str,
    ) -> Decimal:
        metrics = CATEGORY_METRIC_WEIGHTS["convenience"]

        return self._calculate_category_score(
            db=db,
            region_code=region_code,
            metric_weights=metrics,
        )

    # ==================================================
    # Traffic
    # ==================================================

    def _calculate_traffic_score(
        self,
        db: Session,
        region_code: str,
        bus_p50: Decimal,
        bus_p90: Decimal,
    ) -> Decimal:
        bus = self._latest_metric_value(
            db, region_code, MetricKey.COMMUTE_BUS_PASSENGER_DENSITY
        )
        subway = self._latest_metric_value(
            db, region_code, MetricKey.SUBWAY_ACCESSIBILITY_SCORE
        )
        return TrafficScoreCalculator.calculate(
            subway_score=subway,
            bus_density=bus,
            bus_p50=bus_p50,
            bus_p90=bus_p90,
        )

    @staticmethod
    def _latest_metric_value(
        db: Session, region_code: str, metric_key: MetricKey
    ) -> Decimal | None:
        item = (
            db.query(CleanedDatasetValue.metric_value)
            .filter(
                CleanedDatasetValue.region_code == region_code,
                CleanedDatasetValue.metric_key == metric_key,
            )
            .order_by(CleanedDatasetValue.data_version.desc())
            .first()
        )
        return (
            Decimal(item.metric_value)
            if item and item.metric_value is not None
            else None
        )

    @staticmethod
    def _bus_density_percentiles(db: Session) -> tuple[Decimal, Decimal]:
        version = (
            db.query(func.max(CleanedDatasetValue.data_version))
            .filter(
                CleanedDatasetValue.metric_key
                == MetricKey.COMMUTE_BUS_PASSENGER_DENSITY
            )
            .scalar()
        )
        if version is None:
            return Decimal("0"), Decimal("0")
        rows = (
            db.query(CleanedDatasetValue.metric_value)
            .join(Region, Region.region_code == CleanedDatasetValue.region_code)
            .filter(
                Region.sido_code == "11",
                CleanedDatasetValue.metric_key
                == MetricKey.COMMUTE_BUS_PASSENGER_DENSITY,
                CleanedDatasetValue.data_version == version,
            )
            .all()
        )
        return TrafficScoreCalculator.bus_percentiles(
            [Decimal(row.metric_value) for row in rows if row.metric_value is not None]
        )

    # ==================================================
    # Category Score
    # ==================================================

    def _calculate_category_score(
        self,
        db: Session,
        region_code: str,
        metric_weights: dict[str, Decimal],
    ) -> Decimal:
        weighted_scores: list[tuple[Decimal, Decimal]] = []

        for metric_key, weight in metric_weights.items():
            item = (
                db.query(CleanedDatasetValue)
                .filter(
                    CleanedDatasetValue.region_code == region_code,
                    CleanedDatasetValue.metric_key == metric_key,
                )
                .order_by(CleanedDatasetValue.data_version.desc())
                .first()
            )

            if item is None or item.metric_value is None:
                continue

            weighted_scores.append(
                (
                    self._get_metric_score(
                        db=db,
                        item=item,
                    ),
                    weight,
                )
            )

        if not weighted_scores:
            return Decimal("0.00")

        total_weight = sum(weight for _, weight in weighted_scores)
        score = (
            sum(metric_score * weight for metric_score, weight in weighted_scores)
            / total_weight
        )

        return score.quantize(Decimal("0.01"))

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
                func.min(CleanedDatasetValue.metric_value),
                func.max(CleanedDatasetValue.metric_value),
            )
            .filter(
                CleanedDatasetValue.metric_key == item.metric_key,
                CleanedDatasetValue.data_version == item.data_version,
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
        traffic_score: Decimal,
    ) -> Decimal:
        scores = [
            noise_score,
            safety_score,
            convenience_score,
            traffic_score,
        ]

        score = sum(scores) / Decimal(len(scores))

        return score.quantize(Decimal("0.01"))
