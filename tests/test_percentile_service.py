from decimal import Decimal

import pytest

from app.services.percentile_service import PercentileService
from app.core.constants.metric_definition import (
    CATEGORY_METRIC_WEIGHTS,
)


def test_rank_values_higher_is_better_with_ties() -> None:
    ranked = PercentileService.rank_values(
        values=[
            ("A", Decimal("10")),
            ("B", Decimal("20")),
            ("C", Decimal("20")),
            ("D", Decimal("5")),
        ],
        direction="higher_is_better",
    )

    result = {
        region_code: (rank_order, top_percent)
        for (
            region_code,
            _value,
            rank_order,
            _cohort_size,
            top_percent,
        ) in ranked
    }

    assert result["B"] == (1, Decimal("25.00"))
    assert result["C"] == (1, Decimal("25.00"))
    assert result["A"] == (3, Decimal("75.00"))
    assert result["D"] == (4, Decimal("100.00"))


def test_rank_values_lower_is_better() -> None:
    ranked = PercentileService.rank_values(
        values=[
            ("A", Decimal("3")),
            ("B", Decimal("1")),
            ("C", Decimal("2")),
        ],
        direction="lower_is_better",
    )

    assert [item[0] for item in ranked] == ["B", "C", "A"]
    assert [item[2] for item in ranked] == [1, 2, 3]


def test_category_metric_weights_sum_to_one() -> None:
    for weights in CATEGORY_METRIC_WEIGHTS.values():
        assert sum(weights.values()) == Decimal("1.00")


def test_display_percentile_keeps_top_half() -> None:
    assert PercentileService.build_display_percentile(
        rank_order=12,
        cohort_size=467,
        top_percent=Decimal("2.57"),
    ) == ("상위", 3)


def test_display_percentile_converts_bottom_half() -> None:
    assert PercentileService.build_display_percentile(
        rank_order=415,
        cohort_size=467,
        top_percent=Decimal("88.87"),
    ) == ("하위", 11)


def test_display_percentile_treats_fifty_percent_as_top() -> None:
    assert PercentileService.build_display_percentile(
        rank_order=2,
        cohort_size=4,
        top_percent=Decimal("50.00"),
    ) == ("상위", 50)


def test_display_percentile_caps_odd_cohort_middle_at_fifty() -> None:
    assert PercentileService.build_display_percentile(
        rank_order=234,
        cohort_size=467,
        top_percent=Decimal("50.11"),
    ) == ("하위", 50)


def test_display_percentile_last_place_is_not_zero() -> None:
    assert PercentileService.build_display_percentile(
        rank_order=467,
        cohort_size=467,
        top_percent=Decimal("100.00"),
    ) == ("하위", 1)


@pytest.mark.parametrize(
    "metric_key",
    [
        "flood_event_count",
        "noise_construction_site_count",
        "noise_complaint_count",
        "commute_bus_passenger_density",
    ],
)
def test_lower_is_better_quantity_metrics_invert_only_display_label(
    metric_key: str,
) -> None:
    assert PercentileService.build_metric_display_percentile(
        metric_key=metric_key,
        rank_order=5,
        cohort_size=100,
        top_percent=Decimal("5.00"),
    ) == ("하위", 5)
    assert PercentileService.build_metric_display_percentile(
        metric_key=metric_key,
        rank_order=96,
        cohort_size=100,
        top_percent=Decimal("96.00"),
    ) == ("상위", 5)


def test_other_metrics_keep_display_label() -> None:
    assert PercentileService.build_metric_display_percentile(
        metric_key="cctv_count",
        rank_order=5,
        cohort_size=100,
        top_percent=Decimal("5.00"),
    ) == ("상위", 5)


def test_bus_density_percentile_displays_actual_quantity_rank() -> None:
    assert PercentileService.build_metric_display_percentile(
        metric_key="commute_bus_passenger_density",
        rank_order=5,
        cohort_size=100,
        top_percent=Decimal("5.00"),
    ) == ("하위", 5)
    assert PercentileService.build_metric_display_percentile(
        metric_key="commute_bus_passenger_density",
        rank_order=96,
        cohort_size=100,
        top_percent=Decimal("96.00"),
    ) == ("상위", 5)
