from sqlalchemy.orm import Session

from app.core.constants.dataset import DatasetCode
from app.core.constants.metric import MetricKey
from app.models.cleaned_dataset_value import CleanedDatasetValue
from app.services.population_value_formatter import round_population_ratio


class PopulationVisualizationBuilder:

    METRIC_KEYS = (
        MetricKey.POPULATION_TOTAL,
        MetricKey.POPULATION_DOMESTIC,
        MetricKey.POPULATION_FOREIGN,
        MetricKey.POPULATION_DOMESTIC_RATIO,
        MetricKey.POPULATION_FOREIGN_RATIO,
    )

    @classmethod
    def build(
        cls,
        db: Session,
        region_code: str,
    ) -> dict | None:
        rows = (
            db.query(CleanedDatasetValue)
            .filter(
                CleanedDatasetValue.dataset_code == DatasetCode.POPULATION,
                CleanedDatasetValue.region_code == region_code,
                CleanedDatasetValue.metric_key.in_(cls.METRIC_KEYS),
            )
            .order_by(CleanedDatasetValue.data_version.desc())
            .all()
        )

        if not rows:
            return None

        latest_version = rows[0].data_version
        values = {
            row.metric_key: float(row.metric_value)
            for row in rows
            if row.data_version == latest_version
        }

        total = values.get(MetricKey.POPULATION_TOTAL)
        domestic = values.get(MetricKey.POPULATION_DOMESTIC)
        foreign = values.get(MetricKey.POPULATION_FOREIGN)

        if total is None or domestic is None or foreign is None:
            return None

        domestic_ratio = values.get(MetricKey.POPULATION_DOMESTIC_RATIO)
        foreign_ratio = values.get(MetricKey.POPULATION_FOREIGN_RATIO)

        if domestic_ratio is None and total > 0:
            domestic_ratio = domestic / total * 100
        if foreign_ratio is None and total > 0:
            foreign_ratio = foreign / total * 100

        return {
            "data_version": latest_version,
            "total": round(total, 1),
            "domestic": round(domestic, 1),
            "foreign": round(foreign, 1),
            "domestic_ratio": float(round_population_ratio(domestic_ratio or 0)),
            "foreign_ratio": float(round_population_ratio(foreign_ratio or 0)),
        }
