from app.core.constants.metric import MetricKey


class ElementaryschoolAggregator:

    @classmethod
    def build_metrics(
        cls,
        rows: list[dict],
    ) -> dict[str, float]:

        if not rows:
            return {}

        return {
            MetricKey.ELEMENTARY_SCHOOL_COUNT: float(
                rows[0]["elementaryschool_count"]
            )
        }