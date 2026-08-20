from app.core.constants.metric import (
    MetricKey,
)


class ConstructionAggregator:

    @classmethod
    def build_metrics(
        cls,
        rows: list[dict],
    ) -> dict[str, float]:

        return {
            MetricKey.NOISE_CONSTRUCTION_SITE_COUNT: float(
                len(rows)
            ),
        }