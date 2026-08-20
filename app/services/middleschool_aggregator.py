from app.core.constants.metric import MetricKey


class MiddleschoolAggregator:

    @classmethod
    def build_metrics(
        cls,
        rows: list[dict],
    ) -> dict[str, float]:

        if not rows:
            return {}

        return {
            MetricKey.MIDDLE_SCHOOL_COUNT: float(
                rows[0]["middleschool_count"]
            )
        }