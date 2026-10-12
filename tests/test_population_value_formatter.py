from decimal import Decimal

import pytest

from app.services.population_value_formatter import round_population_ratio


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (Decimal("0.94"), Decimal("0.9")),
        (Decimal("0.95"), Decimal("1.0")),
        (Decimal("2.94"), Decimal("2.9")),
        (Decimal("2.95"), Decimal("3.0")),
    ],
)
def test_population_ratio_is_rounded_to_one_decimal(value, expected) -> None:
    assert round_population_ratio(value) == expected
