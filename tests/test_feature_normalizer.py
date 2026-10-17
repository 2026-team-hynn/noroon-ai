from decimal import Decimal

from app.core.constants.metric import MetricKey
from app.feature.feature_normalizer import FeatureNormalizer


def test_lower_noise_density_gets_higher_score() -> None:
    normalizer = FeatureNormalizer()

    low_density = normalizer.normalize(
        metric_key=MetricKey.NOISE_COMPLAINT_COUNT_PER_AREA,
        value=Decimal("1"),
        min_value=Decimal("1"),
        max_value=Decimal("10"),
    )
    high_density = normalizer.normalize(
        metric_key=MetricKey.NOISE_COMPLAINT_COUNT_PER_AREA,
        value=Decimal("10"),
        min_value=Decimal("1"),
        max_value=Decimal("10"),
    )

    assert low_density == Decimal("100.00")
    assert high_density == Decimal("0.00")


def test_higher_cctv_density_gets_higher_score() -> None:
    normalizer = FeatureNormalizer()

    low_density = normalizer.normalize(
        metric_key=MetricKey.CCTV_COUNT_PER_AREA,
        value=Decimal("1"),
        min_value=Decimal("1"),
        max_value=Decimal("10"),
    )
    high_density = normalizer.normalize(
        metric_key=MetricKey.CCTV_COUNT_PER_AREA,
        value=Decimal("10"),
        min_value=Decimal("1"),
        max_value=Decimal("10"),
    )

    assert low_density == Decimal("0.00")
    assert high_density == Decimal("100.00")


def test_higher_commute_bus_density_gets_reverse_score() -> None:
    normalizer = FeatureNormalizer()

    low_density = normalizer.normalize(
        metric_key=MetricKey.COMMUTE_BUS_PASSENGER_DENSITY,
        value=Decimal("100"),
        min_value=Decimal("100"),
        max_value=Decimal("10000"),
    )
    high_density = normalizer.normalize(
        metric_key=MetricKey.COMMUTE_BUS_PASSENGER_DENSITY,
        value=Decimal("10000"),
        min_value=Decimal("100"),
        max_value=Decimal("10000"),
    )

    assert low_density == Decimal("100.00")
    assert high_density == Decimal("0.00")
