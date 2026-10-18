import math
from decimal import Decimal, ROUND_HALF_UP


class TrafficScoreCalculator:
    """Score rail access and apply only a small high-density bus penalty."""

    BUS_WEIGHT = Decimal("0.05")
    SUBWAY_WEIGHT = Decimal("0.95")
    BUS_MAX_PENALTY = Decimal("10")

    @staticmethod
    def bus_percentiles(values: list[Decimal]) -> tuple[Decimal, Decimal]:
        non_negative = sorted(max(Decimal("0"), value) for value in values)
        if not non_negative:
            return Decimal("0"), Decimal("0")
        middle = len(non_negative) // 2
        median = (
            non_negative[middle]
            if len(non_negative) % 2
            else (non_negative[middle - 1] + non_negative[middle]) / 2
        )
        return median, non_negative[math.ceil(len(non_negative) * 0.9) - 1]

    @staticmethod
    def bus_pressure_score(
        value: Decimal, p50: Decimal, p90: Decimal
    ) -> Decimal:
        if value <= p50 or p90 <= p50:
            return Decimal("0.00")
        ratio = min(
            1.0,
            (math.log1p(float(value)) - math.log1p(float(p50)))
            / (math.log1p(float(p90)) - math.log1p(float(p50))),
        )
        return (Decimal(str(ratio)) * 100).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

    @classmethod
    def calculate(
        cls,
        subway_score: Decimal | None,
        bus_density: Decimal | None,
        bus_p50: Decimal,
        bus_p90: Decimal,
    ) -> Decimal:
        # Low passenger density never gives a positive accessibility bonus.
        rail = max(Decimal("0"), min(Decimal("100"), subway_score or 0))
        pressure = cls.bus_pressure_score(
            bus_density or Decimal("0"), bus_p50, bus_p90
        )
        penalty = cls.BUS_MAX_PENALTY * pressure / Decimal("100")
        return max(Decimal("0"), rail - penalty).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
