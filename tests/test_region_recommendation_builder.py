from app.services.region_recommendation_builder import RegionRecommendationBuilder
from app.schemas.feature import RegionRecommendationGroups


def test_traffic_recommendation_uses_bus_and_subway_together() -> None:
    recommendations = RegionRecommendationBuilder._build_traffic_recommendations(
        region_code="samsung",
        profiles={
            "samsung": {
                "bus_score": 37.18,
                "subway_score": 100.0,
                "traffic_score": 68.59,
            },
            "gusan": {
                "bus_score": 37.01,
                "subway_score": 21.04,
                "traffic_score": 29.02,
            },
            "nonhyeon": {
                "bus_score": 38.16,
                "subway_score": 100.0,
                "traffic_score": 69.08,
            },
        },
        scores={"gusan": 57.98, "nonhyeon": 62.46},
        names={"gusan": "구산동", "nonhyeon": "논현동"},
    )

    assert [item["region_name"] for item in recommendations] == [
        "논현동",
        "구산동",
    ]
    assert recommendations[0]["comparison_value"] == 69.1
    assert recommendations[0]["difference"] == 0.7


def test_recommendation_response_uses_traffic_key() -> None:
    groups = RegionRecommendationGroups(
        score=[],
        housing=[],
        traffic=[],
    )

    assert groups.model_dump() == {
        "score": [],
        "housing": [],
        "traffic": [],
    }


def test_monthly_recommendation_values_are_displayed_as_integers() -> None:
    recommendations = RegionRecommendationBuilder._build_value_recommendations(
        region_code="source",
        contract_type="monthly",
        values={"source": 400.0, "target": 423.5},
        scores={"target": 70.0},
        names={"target": "대상동"},
    )

    assert recommendations[0]["comparison_value"] == 424
    assert recommendations[0]["difference"] == 24


def test_jeonse_recommendation_values_are_displayed_to_one_decimal() -> None:
    recommendations = RegionRecommendationBuilder._build_value_recommendations(
        region_code="source",
        contract_type="jeonse",
        values={"source": 1.0, "target": 2.25},
        scores={"target": 70.0},
        names={"target": "대상동"},
    )

    assert recommendations[0]["comparison_value"] == 2.3
    assert recommendations[0]["difference"] == 1.3
