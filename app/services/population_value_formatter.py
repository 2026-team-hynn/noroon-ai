from decimal import Decimal
from decimal import ROUND_HALF_UP


def round_population_ratio(value: Decimal | float | int) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
