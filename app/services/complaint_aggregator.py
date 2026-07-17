from app.core.constants.metric import (
    MetricKey,
)


class ComplaintAggregator:

    @classmethod
    def build_metrics(
        cls,
        rows: list[dict],
    ) -> dict[str, float]:

        if not rows:
            return {}

        return {
            MetricKey.NOISE_COMPLAINT_COUNT: float(
                rows[0]["complaint_count"]
            ),
        }