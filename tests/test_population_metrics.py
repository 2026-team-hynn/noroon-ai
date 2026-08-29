from app.core.constants.metric import MetricKey
from app.pipelines.population_pipeline import PopulationPipeline


def test_population_group_ratios_are_percent_values() -> None:
    payload = {
        "TOTAL": 100,
        "MALE": 50,
        "FEMALE": 50,
    }

    for age_key in (
        "0_9",
        "10_19",
        "20_29",
        "30_39",
        "40_49",
        "50_59",
        "60_69",
        "70_79",
        "80_89",
        "90_99",
        "100_plus",
    ):
        payload[f"MALE_{age_key}"] = 5
        payload[f"FEMALE_{age_key}"] = 5

    payload["MALE_100_plus"] = 0
    payload["FEMALE_100_plus"] = 0

    metrics = PopulationPipeline._build_metrics(payload)

    assert metrics[MetricKey.POPULATION_AGE_UNDER_20_RATIO] == 20
    assert metrics[MetricKey.POPULATION_AGE_20_39_RATIO] == 20
    assert metrics[MetricKey.POPULATION_AGE_40_59_RATIO] == 20
    assert metrics[MetricKey.POPULATION_AGE_60_79_RATIO] == 20
    assert metrics[MetricKey.POPULATION_AGE_80_PLUS_RATIO] == 20
