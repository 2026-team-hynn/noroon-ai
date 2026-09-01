from decimal import Decimal

from app.feature.feature_builder import FeatureBuilder


def test_base_score_uses_four_published_categories() -> None:
    score = FeatureBuilder()._calculate_base_score(
        noise_score=Decimal("40"),
        safety_score=Decimal("60"),
        convenience_score=Decimal("80"),
        traffic_score=Decimal("100"),
    )

    assert score == Decimal("70.00")
