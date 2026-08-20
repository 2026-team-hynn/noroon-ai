from app.core.constants.metric import (
    MetricKey,
)


class FloodAggregator:

    @classmethod
    def build_metrics(
        cls,
        rows: list[dict],
    ) -> dict[str, float]:

        return {
            MetricKey.FLOOD_EVENT_COUNT: float(
                len(rows)
            ),
        }