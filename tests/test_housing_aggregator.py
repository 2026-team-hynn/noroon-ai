from decimal import Decimal

from app.services.housing_aggregator import HousingAggregator


def test_build_metrics_separates_jeonse_and_monthly_rent() -> None:
    rows = [
        {"deposit": 30000, "monthly_rent": 0},
        {"deposit": 30000, "monthly_rent": 0},
        {"deposit": 1000, "monthly_rent": 70},
        {"deposit": 5000, "monthly_rent": 70},
    ]

    assert HousingAggregator.build_metrics(rows) == {
        "housing_jeonse_deposit": Decimal("3.00"),
        "housing_monthly_rent": 70,
    }


def test_build_metrics_does_not_use_monthly_deposit() -> None:
    rows = [{"deposit": 50000, "monthly_rent": 45}]

    assert HousingAggregator.build_metrics(rows) == {
        "housing_monthly_rent": 45,
    }


def test_build_metrics_excludes_monthly_rent_below_minimum() -> None:
    rows = [
        {"deposit": 20000, "monthly_rent": 2},
        {"deposit": 1000, "monthly_rent": 29},
        {"deposit": 1000, "monthly_rent": 30},
        {"deposit": 1000, "monthly_rent": 30},
        {"deposit": 1000, "monthly_rent": 40},
    ]

    assert HousingAggregator.build_metrics(rows) == {
        "housing_monthly_rent": 30,
    }


def test_build_metrics_keeps_jeonse_below_monthly_minimum() -> None:
    rows = [{"deposit": 20000, "monthly_rent": 0}]

    assert HousingAggregator.build_metrics(rows) == {
        "housing_jeonse_deposit": Decimal("2.00"),
    }
