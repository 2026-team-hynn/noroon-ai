from app.core.constants.metric import (
    MetricKey,
)


class CctvAggregator:

    @classmethod
    def build_metrics(
        cls,
        rows: list[dict],
    ) -> dict[str, float]:

        if not rows:
            return {}

        return {
            MetricKey.CCTV_COUNT: float(
                rows[0]["cctv_count"]
            ),
        }