from decimal import Decimal

import pytest

from app.core.constants.metric import MetricKey
from app.schemas.feature import HousingVisualizationMetric
from app.schemas.feature import RegionRecommendationItem
from app.services.housing_value_formatter import format_housing_metric_value
from app.services.housing_value_formatter import format_housing_value
from app.services.housing_visualization_builder import HousingVisualizationBuilder


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (Decimal("423.33"), 423),
        (Decimal("423.49"), 423),
        (Decimal("423.50"), 424),
        (Decimal("0"), 0),
        (None, None),
    ],
)
def test_monthly_value_is_rounded_to_integer(value, expected) -> None:
    assert format_housing_value(value, "monthly") == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (Decimal("1.24"), 1.2),
        (Decimal("1.25"), 1.3),
        (Decimal("1.26"), 1.3),
        (Decimal("0"), 0.0),
        (None, None),
    ],
)
def test_jeonse_value_is_rounded_to_one_decimal(value, expected) -> None:
    assert format_housing_value(value, "jeonse") == expected


def test_housing_metric_formatter_only_changes_housing_values() -> None:
    assert format_housing_metric_value(
        MetricKey.HOUSING_MONTHLY_RENT,
        Decimal("100.50"),
    ) == 101
    assert format_housing_metric_value(
        MetricKey.HOUSING_JEONSE_DEPOSIT,
        Decimal("2.25"),
    ) == 2.3
    assert format_housing_metric_value("cctv_count", Decimal("2.25")) == Decimal(
        "2.25"
    )


def test_housing_response_schemas_preserve_display_precision() -> None:
    monthly = HousingVisualizationMetric(count=1, value=423)
    jeonse = RegionRecommendationItem(
        region_code="1111010100",
        region_name="청운동",
        rank=1,
        base_score=80.0,
        comparison_value=2.3,
        difference=0.1,
    )

    assert monthly.model_dump()["value"] == 423
    assert isinstance(monthly.model_dump()["value"], int)
    assert jeonse.model_dump()["comparison_value"] == 2.3


def test_seoul_average_uses_contract_display_precision() -> None:
    assert HousingVisualizationBuilder._build_seoul_statistics(
        count=3,
        average=423.5,
        contract_type="monthly",
    ) == {"count": 3, "average": 424}
    assert HousingVisualizationBuilder._build_seoul_statistics(
        count=3,
        average=2.25,
        contract_type="jeonse",
    ) == {"count": 3, "average": 2.3}
