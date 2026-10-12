import math

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.constants.metric import MetricKey
from app.models.cleaned_dataset_value import CleanedDatasetValue
from app.models.region import Region
from app.models.region_feature import RegionFeature
from app.models.region_similarity import RegionSimilarity
from app.feature.feature_normalizer import FeatureNormalizer
from app.services.housing_value_formatter import format_housing_value


class RegionRecommendationBuilder:

    TOP_N = 5
    SIMILARITY_MODEL_VERSION = settings.SIMILARITY_MODEL_VERSION

    @classmethod
    def build(
        cls,
        db: Session,
        region_code: str,
        feature_version: str,
        contract_type: str,
    ) -> dict:
        scores, names = cls._load_scores_and_names(
            db=db,
            feature_version=feature_version,
        )

        return {
            "score": cls._build_score_recommendations(
                db=db,
                region_code=region_code,
                feature_version=feature_version,
                contract_type=contract_type,
                scores=scores,
                names=names,
            ),
            "housing": cls._build_value_recommendations(
                region_code=region_code,
                contract_type=contract_type,
                values=cls._load_housing_values(
                    db=db,
                    contract_type=contract_type,
                ),
                scores=scores,
                names=names,
            ),
            "traffic": cls._build_traffic_recommendations(
                region_code=region_code,
                profiles=cls._load_traffic_profiles(
                    db=db,
                    feature_version=feature_version,
                ),
                scores=scores,
                names=names,
            ),
        }

    @classmethod
    def _load_scores_and_names(
        cls,
        db: Session,
        feature_version: str,
    ) -> tuple[dict[str, float], dict[str, str]]:
        rows = (
            db.query(RegionFeature.region_code, RegionFeature.base_score, Region.region_name)
            .join(Region, Region.region_code == RegionFeature.region_code)
            .filter(RegionFeature.feature_version == feature_version)
            .all()
        )
        return (
            {region_code: float(score) for region_code, score, _ in rows},
            {region_code: name for region_code, _, name in rows},
        )

    @classmethod
    def _build_score_recommendations(
        cls,
        db: Session,
        region_code: str,
        feature_version: str,
        contract_type: str,
        scores: dict[str, float],
        names: dict[str, str],
    ) -> list[dict]:
        rows = (
            db.query(RegionSimilarity.similar_region_code)
            .filter(
                RegionSimilarity.region_code == region_code,
                RegionSimilarity.feature_version == feature_version,
                RegionSimilarity.model_version == cls.SIMILARITY_MODEL_VERSION,
                RegionSimilarity.contract_type == contract_type,
            )
            .all()
        )
        candidates = [
            candidate_code
            for (candidate_code,) in rows
            if candidate_code in scores
        ]
        candidates.sort(
            key=lambda code: (-scores[code], names.get(code, ""), code)
        )
        return cls._as_items(candidates[:cls.TOP_N], scores, names)

    @classmethod
    def _load_housing_values(
        cls,
        db: Session,
        contract_type: str,
    ) -> dict[str, float]:
        metric_key = (
            MetricKey.HOUSING_JEONSE_DEPOSIT
            if contract_type == "jeonse"
            else MetricKey.HOUSING_MONTHLY_RENT
        )
        return cls._load_latest_metric_values(
            db=db,
            metric_keys=(metric_key,),
        )[metric_key]

    @classmethod
    def _load_traffic_profiles(
        cls,
        db: Session,
        feature_version: str,
    ) -> dict[str, dict[str, float]]:
        metric_keys = (
            MetricKey.COMMUTE_BUS_PASSENGER_DENSITY,
            MetricKey.SUBWAY_ACCESSIBILITY_SCORE,
        )
        values = cls._load_latest_metric_values(db=db, metric_keys=metric_keys)
        bus_values = values[MetricKey.COMMUTE_BUS_PASSENGER_DENSITY]
        subway_values = values[MetricKey.SUBWAY_ACCESSIBILITY_SCORE]
        if not bus_values or not subway_values:
            return {}

        bus_min = min(bus_values.values())
        bus_max = max(bus_values.values())
        normalizer = FeatureNormalizer()
        traffic_scores = {
            region_code: float(traffic_score)
            for region_code, traffic_score in db.query(
                RegionFeature.region_code,
                RegionFeature.traffic_score,
            ).filter(
                RegionFeature.feature_version == feature_version,
            )
        }
        common_codes = set(bus_values) & set(subway_values) & set(traffic_scores)
        return {
            region_code: {
                "bus_score": float(
                    normalizer.normalize(
                        metric_key=MetricKey.COMMUTE_BUS_PASSENGER_DENSITY,
                        value=bus_values[region_code],
                        min_value=bus_min,
                        max_value=bus_max,
                    )
                ),
                "subway_score": float(subway_values[region_code]),
                "traffic_score": traffic_scores[region_code],
            }
            for region_code in common_codes
        }

    @classmethod
    def _build_traffic_recommendations(
        cls,
        region_code: str,
        profiles: dict[str, dict[str, float]],
        scores: dict[str, float],
        names: dict[str, str],
    ) -> list[dict]:
        source = profiles.get(region_code)
        if source is None:
            return []

        candidates = [
            candidate_code
            for candidate_code in profiles
            if candidate_code != region_code and candidate_code in scores
        ]
        distances = {
            code: math.sqrt(
                0.5
                * (profiles[code]["bus_score"] - source["bus_score"]) ** 2
                + 0.5
                * (profiles[code]["subway_score"] - source["subway_score"])
                ** 2
            )
            for code in candidates
        }
        candidates.sort(
            key=lambda code: (
                distances[code],
                -scores[code],
                names.get(code, ""),
                code,
            )
        )
        return [
            {
                "region_code": code,
                "region_name": names[code],
                "rank": rank,
                "base_score": round(scores[code], 2),
                "comparison_value": round(profiles[code]["traffic_score"], 1),
                "difference": round(distances[code], 1),
            }
            for rank, code in enumerate(candidates[: cls.TOP_N], start=1)
        ]

    @staticmethod
    def _load_latest_metric_values(
        db: Session,
        metric_keys: tuple[str, ...],
    ) -> dict[str, dict[str, float]]:
        rows = (
            db.query(CleanedDatasetValue)
            .filter(CleanedDatasetValue.metric_key.in_(metric_keys))
            .order_by(CleanedDatasetValue.data_version.desc())
            .all()
        )
        latest_version_by_metric: dict[str, str] = {}
        result: dict[str, dict[str, float]] = {
            metric_key: {} for metric_key in metric_keys
        }

        for row in rows:
            version = latest_version_by_metric.setdefault(
                row.metric_key,
                row.data_version,
            )
            if row.data_version == version:
                result[row.metric_key][row.region_code] = float(row.metric_value)

        return result

    @classmethod
    def _build_value_recommendations(
        cls,
        region_code: str,
        contract_type: str,
        values: dict[str, float],
        scores: dict[str, float],
        names: dict[str, str],
    ) -> list[dict]:
        source_value = values.get(region_code)
        if source_value is None:
            return []

        candidates = [
            candidate_code
            for candidate_code in values
            if candidate_code != region_code and candidate_code in scores
        ]
        candidates.sort(
            key=lambda code: (
                round(abs(values[code] - source_value), 1),
                -scores[code],
                names.get(code, ""),
                code,
            )
        )
        return cls._as_items(
            candidates[:cls.TOP_N],
            scores=scores,
            names=names,
            values=values,
            source_value=source_value,
            contract_type=contract_type,
        )

    @staticmethod
    def _as_items(
        candidate_codes: list[str],
        scores: dict[str, float],
        names: dict[str, str],
        values: dict[str, float] | None = None,
        source_value: float | None = None,
        contract_type: str | None = None,
    ) -> list[dict]:
        result = []

        for rank, candidate_code in enumerate(candidate_codes, start=1):
            value = values.get(candidate_code) if values else None
            result.append(
                {
                    "region_code": candidate_code,
                    "region_name": names[candidate_code],
                    "rank": rank,
                    "base_score": round(scores[candidate_code], 2),
                    "comparison_value": (
                        format_housing_value(value, contract_type)
                        if value is not None and contract_type is not None
                        else None
                    ),
                    "difference": (
                        format_housing_value(
                            abs(value - source_value),
                            contract_type,
                        )
                        if (
                            value is not None
                            and source_value is not None
                            and contract_type is not None
                        )
                        else None
                    ),
                }
            )

        return result
