from decimal import Decimal

from app.batch.build_housing_metrics import _to_eok


def test_to_eok_converts_ten_thousand_krw_to_eok() -> None:
    assert _to_eok(60000) == Decimal("6.00")
    assert _to_eok(4000) == Decimal("0.40")
    assert _to_eok(5520) == Decimal("0.55")
