from collections import Counter
from collections import defaultdict


class HousingAggregator:
    @staticmethod
    def get_region_monthly_costs(
        rows: list[dict],
    ) -> dict[str, float]:
        grouped = defaultdict(list)

        for row in rows:
            grouped[
                row["umd_nm"]
            ].append(
                round(
                    row["monthly_cost"],
                    0,
                )
            )

        result = {}

        for region_name, costs in grouped.items():
            result[region_name] = (
                Counter(costs)
                .most_common(1)[0][0]
            )

        return result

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