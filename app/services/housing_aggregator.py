from collections import Counter
from decimal import Decimal, ROUND_HALF_UP

from app.core.config import settings


class HousingAggregator:

    @classmethod
    def build_metrics(
        cls,
        rows: list[dict],
    ) -> dict[str, float]:

        metrics = {}
        jeonse_deposits = [
            row.get("deposit")
            for row in rows
            if (row.get("monthly_rent") or 0) == 0
            and (row.get("deposit") or 0) > 0
        ]
        monthly_rents = [
            row.get("monthly_rent")
            for row in rows
            if (row.get("monthly_rent") or 0)
            >= settings.HOUSING_MIN_MONTHLY_RENT
        ]

        if jeonse_deposits:
            metrics["housing_jeonse_deposit"] = (
                Decimal(str(cls.get_mode(jeonse_deposits))) / Decimal("10000")
            ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if monthly_rents:
            metrics["housing_monthly_rent"] = cls.get_mode(
                monthly_rents
            )

        return metrics

    @staticmethod
    def get_mode(values: list[float]) -> float:
        return Counter(values).most_common(1)[0][0]
