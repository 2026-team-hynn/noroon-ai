from collections import Counter


class HousingAggregator:

    METRIC_TYPES = (
        "officetel",
        "rowhouse",
        "apartment",
    )

    @classmethod
    def build_metrics(
        cls,
        rows: list[dict],
    ) -> dict[str, float]:

        metrics = {}

        values = []

        for housing_type in cls.METRIC_TYPES:

            mode = cls.get_mode_monthly_cost(
                rows=rows,
                housing_type=housing_type,
            )

            if mode is None:
                continue

            metric_key = (
                f"{housing_type}_mode"
            )

            metrics[metric_key] = mode

            values.append(mode)

        if values:

            metrics["housing_cost"] = (
                cls.get_average_cost(values)
            )

        return metrics

    @staticmethod
    def get_mode_monthly_cost(
        rows: list[dict],
        housing_type: str,
    ) -> float | None:

        costs = []

        for row in rows:

            if (
                row.get("housing_type")
                != housing_type
            ):
                continue

            monthly_cost = row.get(
                "monthly_cost"
            )

            if monthly_cost is None:
                continue

            if monthly_cost <= 0:
                continue

            costs.append(
                monthly_cost
            )

        if not costs:
            return None

        return Counter(
            costs
        ).most_common(1)[0][0]

    @staticmethod
    def get_average_cost(
        values: list[float],
    ) -> float:

        values = [
            value
            for value in values
            if value > 0
        ]

        if not values:
            return 0

        return (
            sum(values)
            / len(values)
        )