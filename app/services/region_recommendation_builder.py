from collections import defaultdict

from sqlalchemy.orm import Session

from app.core.constants.metric import MetricKey
from app.models.cleaned_dataset_value import CleanedDatasetValue
from app.models.region import Region
from app.models.region_feature import RegionFeature
from app.models.region_similarity import RegionSimilarity


class RegionRecommendationBuilder:

    TOP_N = 5
    SIMILARITY_MODEL_VERSION = "basic-v1"

    HOUSING_METRICS = (
        MetricKey.OFFICETEL_MODE,
        MetricKey.ROWHOUSE_MODE,
        MetricKey.APARTMENT_MODE,
    )

    @classmethod
    def build(
        cls,
        db: Session,
        region_code: str,
        feature_version: str,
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
                scores=scores,
                names=names,
            ),
            "housing": cls._build_value_recommendations(
                region_code=region_code,
                values=cls._load_housing_averages(db=db),
                scores=scores,
                names=names,
            ),
            "commute_bus": cls._build_value_recommendations(
                region_code=region_code,
                values=cls._load_commute_bus_densities(db=db),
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
        scores: dict[str, float],
        names: dict[str, str],
    ) -> list[dict]:
        rows = (
            db.query(RegionSimilarity.similar_region_code)
            .filter(
                RegionSimilarity.region_code == region_code,
                RegionSimilarity.feature_version == feature_version,
                RegionSimilarity.model_version == cls.SIMILARITY_MODEL_VERSION,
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
    def _load_housing_averages(cls, db: Session) -> dict[str, float]:
        values = cls._load_latest_metric_values(db=db, metric_keys=cls.HOUSING_METRICS)
        values_by_region: dict[str, list[float]] = defaultdict(list)

        for metric_key in cls.HOUSING_METRICS:
            for region_code, value in values[metric_key].items():
                if value > 0:
                    values_by_region[region_code].append(value)

        return {
            region_code: sum(region_values) / len(region_values)
            for region_code, region_values in values_by_region.items()
            if region_values
        }

    @classmethod
    def _load_commute_bus_densities(cls, db: Session) -> dict[str, float]:
        metric_keys = (
            MetricKey.BUS_MORNING_PASSENGER,
            MetricKey.BUS_EVENING_PASSENGER,
            MetricKey.ESTIMATED_LEGAL_DONG_AREA,
        )
        values = cls._load_latest_metric_values(db=db, metric_keys=metric_keys)
        result = {}

        for region_code, area in values[MetricKey.ESTIMATED_LEGAL_DONG_AREA].items():
            morning = values[MetricKey.BUS_MORNING_PASSENGER].get(region_code)
            evening = values[MetricKey.BUS_EVENING_PASSENGER].get(region_code)

            if area <= 0 or morning is None or evening is None:
                continue

            result[region_code] = ((morning + evening) / 2) / area

        return result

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
        )

    @staticmethod
    def _as_items(
        candidate_codes: list[str],
        scores: dict[str, float],
        names: dict[str, str],
        values: dict[str, float] | None = None,
        source_value: float | None = None,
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
                    "comparison_value": round(value, 1) if value is not None else None,
                    "difference": (
                        round(abs(value - source_value), 1)
                        if value is not None and source_value is not None
                        else None
                    ),
                }
            )

        return result
