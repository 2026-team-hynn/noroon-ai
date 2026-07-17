from collections import Counter
from app.core.constants.housing import (
    HousingType,
)

class HousingAggregator:

    METRIC_TYPES = (
        HousingType.OFFICETEL,
        HousingType.ROWHOUSE,
        HousingType.APARTMENT,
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
                rows,
                housing_type,
            )

            metrics[
                f"{housing_type}_mode"
            ] = mode

            if mode > 0:
                values.append(mode)

        metrics["housing_cost"] = (
            cls.get_average_cost(values)
        )

        return metrics

    @staticmethod
    def get_mode_monthly_cost(
        rows: list[dict],
        housing_type: str,
    ) -> float:

        costs = [
            row["monthly_cost"]
            for row in rows
            if row["housing_type"] == housing_type
        ]

        if not costs:
            return 0

        return Counter(costs).most_common(1)[0][0]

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

        return sum(values) / len(values)