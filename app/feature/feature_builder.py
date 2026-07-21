from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.cleaned_dataset_value import CleanedDatasetValue
from app.core.constants.metric import MetricKey

from app.feature.feature_normalizer import FeatureNormalizer
from sqlalchemy import func

class FeatureBuilder:
    """
    cleaned_dataset_value를 기반으로
    Region Feature를 생성
    """

    def __init__(self):
        self.normalizer = FeatureNormalizer()
        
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

            housing_score = self._calculate_housing_score(
                db=db,
                region_code=region_code,
                data_version=data_version,
            )

            noise_score = self._calculate_noise_score(
                db=db,
                region_code=region_code,
                data_version=data_version,
            )

            safety_score = self._calculate_safety_score(
                db=db,
                region_code=region_code,
                data_version=data_version,
            )

            convenience_score = self._calculate_convenience_score(
                db=db,
                region_code=region_code,
                data_version=data_version,
            )

            education_score = self._calculate_education_score(
                db=db,
                region_code=region_code,
                data_version=data_version,
            )

            base_score = self._calculate_base_score(
                housing_score=housing_score,
                noise_score=noise_score,
                safety_score=safety_score,
                convenience_score=convenience_score,
                education_score=education_score,
            )

            features.append(
                {
                    "region_code": region_code,
                    "housing_score": housing_score,
                    "noise_score": noise_score,
                    "safety_score": safety_score,
                    "convenience_score": convenience_score,
                    "traffic_score": Decimal("0"),
                    "education_score": education_score,
                    "base_score": base_score,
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

        scores: list[Decimal] = []

        for metric_key in metrics:
            item = (
                db.query(CleanedDatasetValue)
                .filter(
                    CleanedDatasetValue.region_code == region_code,
                    CleanedDatasetValue.metric_key == metric_key,
                    CleanedDatasetValue.data_version == data_version,
                )
                .first()
            )

            if (
                item is None
                or item.metric_value is None
                or item.metric_value <= 0
            ):
                continue

            scores.append(
                self._get_metric_score(
                    db=db,
                    item=item,
                    data_version=data_version,
                )
            )

        if not scores:
            return Decimal("0")

        return sum(scores) / Decimal(len(scores))
    
    def _calculate_noise_score(
        self,
        db: Session,
        region_code: str,
        data_version: str,
    ) -> Decimal:
        metrics = [
            MetricKey.NOISE_COMPLAINT_COUNT,
            MetricKey.NOISE_CONSTRUCTION_SITE_COUNT,
        ]

        scores: list[Decimal] = []

        for metric_key in metrics:
            item = (
                db.query(CleanedDatasetValue)
                .filter(
                    CleanedDatasetValue.region_code == region_code,
                    CleanedDatasetValue.metric_key == metric_key,
                    CleanedDatasetValue.data_version == data_version,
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
                    data_version=data_version,
                )
            )

        if not scores:
            return Decimal("0")

        return sum(scores) / Decimal(len(scores))

    def _calculate_safety_score(
        self,
        db: Session,
        region_code: str,
        data_version: str,
    ) -> Decimal:
        metrics = [
            MetricKey.FLOOD_EVENT_COUNT,
            MetricKey.CCTV_COUNT,
        ]

        scores: list[Decimal] = []

        for metric_key in metrics:
            item = (
                db.query(CleanedDatasetValue)
                .filter(
                    CleanedDatasetValue.region_code == region_code,
                    CleanedDatasetValue.metric_key == metric_key,
                    CleanedDatasetValue.data_version == data_version,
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
                    data_version=data_version,
                )
            )

        if not scores:
            return Decimal("0")

        return sum(scores) / Decimal(len(scores))

    def _calculate_convenience_score(
        self,
        db: Session,
        region_code: str,
        data_version: str,
    ) -> Decimal:
        metrics = [
            MetricKey.RESTAURANT_COUNT,
            MetricKey.CONVENIENCE_FACILITY_COUNT,
            MetricKey.MEDICAL_FACILITY_COUNT,
            MetricKey.EDUCATION_LEISURE_FACILITY_COUNT,
        ]

        scores: list[Decimal] = []

        for metric_key in metrics:
            item = (
                db.query(CleanedDatasetValue)
                .filter(
                    CleanedDatasetValue.region_code == region_code,
                    CleanedDatasetValue.metric_key == metric_key,
                    CleanedDatasetValue.data_version == data_version,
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
                    data_version=data_version,
                )
            )

        if not scores:
            return Decimal("0")

        return sum(scores) / Decimal(len(scores))

    def _calculate_education_score(
        self,
        db: Session,
        region_code: str,
        data_version: str,
    ) -> Decimal:
        metrics = [
            MetricKey.ELEMENTARY_SCHOOL_COUNT,
            MetricKey.MIDDLE_SCHOOL_COUNT,
            MetricKey.HIGH_SCHOOL_COUNT,
        ]

        scores: list[Decimal] = []

        for metric_key in metrics:
            item = (
                db.query(CleanedDatasetValue)
                .filter(
                    CleanedDatasetValue.region_code == region_code,
                    CleanedDatasetValue.metric_key == metric_key,
                    CleanedDatasetValue.data_version == data_version,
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
                    data_version=data_version,
                )
            )

        if not scores:
            return Decimal("0")

        return sum(scores) / Decimal(len(scores))

    def _get_metric_score(
        self,
        db: Session,
        item: CleanedDatasetValue,
        data_version: str,
    ) -> Decimal:
        min_value, max_value = (
            db.query(
                func.min(CleanedDatasetValue.metric_value),
                func.max(CleanedDatasetValue.metric_value),
            )
            .filter(
                CleanedDatasetValue.metric_key == item.metric_key,
                CleanedDatasetValue.data_version == data_version,
            )
            .one()
        )

        return self.normalizer.normalize(
            metric_key=item.metric_key,
            value=item.metric_value,
            min_value=min_value,
            max_value=max_value,
        )
    def _calculate_base_score(
        self,
        housing_score: Decimal,
        noise_score: Decimal,
        safety_score: Decimal,
        convenience_score: Decimal,
        education_score: Decimal,
    ) -> Decimal:
        scores = [
            housing_score,
            noise_score,
            safety_score,
            convenience_score,
            education_score,
        ]

        return sum(scores) / Decimal(len(scores))