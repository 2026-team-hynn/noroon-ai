from app.core.constants.metric import MetricKey


class HighschoolAggregator:

    @classmethod
    def build_metrics(
        cls,
        rows: list[dict],
    ) -> dict[str, float]:

        if not rows:
            return {}

        return {
            MetricKey.HIGH_SCHOOL_COUNT: float(
                rows[0]["highschool_count"]
            )
        }