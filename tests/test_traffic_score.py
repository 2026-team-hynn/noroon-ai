from decimal import Decimal

from app.feature.traffic_score import TrafficScoreCalculator


def test_bus_pressure_only_penalizes_above_median_and_is_capped() -> None:
    scorer = TrafficScoreCalculator
    p50 = Decimal("500")
    p90 = Decimal("1000")

    assert scorer.bus_pressure_score(Decimal("0"), p50, p90) == Decimal("0.00")
    assert scorer.bus_pressure_score(Decimal("500"), p50, p90) == Decimal("0.00")
    assert scorer.bus_pressure_score(Decimal("750"), p50, p90) > Decimal("0")
    assert scorer.bus_pressure_score(Decimal("750"), p50, p90) < scorer.bus_pressure_score(
        Decimal("1000"), p50, p90
    )
    assert scorer.bus_pressure_score(Decimal("1000"), p50, p90) == Decimal("100.00")
    assert scorer.bus_pressure_score(Decimal("10000"), p50, p90) == Decimal("100.00")


def test_bus_percentiles_use_median_and_nearest_rank_p90() -> None:
    values = [Decimal(index) for index in range(1, 11)]
    assert TrafficScoreCalculator.bus_percentiles(values) == (
        Decimal("5.5"), Decimal("9")
    )


def test_higher_bus_density_reduces_traffic_score_by_at_most_ten_points() -> None:
    low = TrafficScoreCalculator.calculate(
        subway_score=Decimal("80"),
        bus_density=Decimal("100"),
        bus_p50=Decimal("500"),
        bus_p90=Decimal("1000"),
    )
    high = TrafficScoreCalculator.calculate(
        subway_score=Decimal("80"),
        bus_density=Decimal("1000"),
        bus_p50=Decimal("500"),
        bus_p90=Decimal("1000"),
    )
    assert low == Decimal("80.00")
    assert high == Decimal("70.00")


def test_missing_subway_cannot_receive_a_low_bus_density_bonus() -> None:
    assert TrafficScoreCalculator.calculate(
        subway_score=None,
        bus_density=Decimal("1000"),
        bus_p50=Decimal("500"),
        bus_p90=Decimal("1000"),
    ) == Decimal("0.00")
