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


def test_population_domestic_and_foreign_counts() -> None:
    total_payload = {"TOTAL": 1_000, "MALE": 500, "FEMALE": 500}
    resident_payload = {"TOTAL": 910}
    overseas_payload = {"TOTAL": 25}

    metrics = PopulationPipeline._build_metrics(
        payload=total_payload,
        resident_payload=resident_payload,
        overseas_payload=overseas_payload,
    )

    assert metrics[MetricKey.POPULATION_DOMESTIC] == 935
    assert metrics[MetricKey.POPULATION_FOREIGN] == 65
    assert metrics[MetricKey.POPULATION_DOMESTIC_RATIO] == 93.5
    assert metrics[MetricKey.POPULATION_FOREIGN_RATIO] == 6.5


def test_population_ratios_are_recalculated_after_region_split() -> None:
    metrics = {
        MetricKey.POPULATION_TOTAL: 100.0,
        MetricKey.POPULATION_DOMESTIC: 93.5,
        MetricKey.POPULATION_FOREIGN: 6.5,
        MetricKey.POPULATION_AGE_00_09: 10.0,
        MetricKey.POPULATION_AGE_10_19: 10.0,
    }
    split_metrics = {key: value / 10 for key, value in metrics.items()}

    PopulationPipeline._recalculate_ratios(split_metrics)

    assert split_metrics[MetricKey.POPULATION_DOMESTIC_RATIO] == 93.5
    assert split_metrics[MetricKey.POPULATION_FOREIGN_RATIO] == 6.5
    assert split_metrics[MetricKey.POPULATION_AGE_UNDER_20_RATIO] == 20
