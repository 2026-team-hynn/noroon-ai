from collections import Counter


class HousingAggregator:
    @staticmethod
    def get_mode_monthly_cost(
        rows: list[dict],
        housing_type: str,
    ) -> float:
        costs = [
            round(
                row["monthly_cost"],
                0,
            )
            for row in rows
            if row["housing_type"]
            == housing_type
        ]

        if not costs:
            return 0

        return Counter(
            costs
        ).most_common(1)[0][0]

    @staticmethod
    def get_average_cost(
        values: list[float],
    ) -> float:
        valid_values = [
            value
            for value in values
            if value > 0
        ]

        if not valid_values:
            return 0

        return (
            sum(valid_values)
            / len(valid_values)
        )