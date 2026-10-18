from decimal import Decimal

import pytest
from unittest.mock import Mock

from app.feature.traffic_score import TrafficScoreCalculator
from app.services.gemini_summary_service import (
    GeminiCategorySummaryItem,
    GeminiCategorySummaryOutput,
    GeminiSummaryError,
    GeminiSummaryOutput,
    GeminiSummaryService,
)
from app.services.analysis_summary_service import (
    AnalysisSummaryService,
)
from app.services.population_value_formatter import round_population_ratio
from fastapi.testclient import TestClient
from app.main import app


def test_single_summary_releases_db_connection_before_gemini(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db = Mock()
    service = GeminiSummaryService()
    monkeypatch.setattr(
        "app.services.gemini_summary_service.settings.GEMINI_API_KEY", "test-key"
    )
    monkeypatch.setattr(
        "app.services.gemini_summary_service.settings.GEMINI_FILE_SEARCH_STORE_NAME",
        "test-store",
    )
    monkeypatch.setattr(
        service,
        "_build_payload",
        lambda **_kwargs: {"regions": [{}], "calculation_version": "test"},
    )
    monkeypatch.setattr(service, "_summary_violations", lambda *_args, **_kwargs: [])
    monkeypatch.setattr(
        service,
        "_comparison_mentioned_metrics",
        lambda **kwargs: kwargs["mentioned_metrics"],
    )

    def generate(_prompt: str, _response_model: type) -> GeminiSummaryOutput:
        db.rollback.assert_called_once()
        return GeminiSummaryOutput(
            summary="안전한 편입니다.", mentioned_metrics=[], data_warning=False
        )

    monkeypatch.setattr(service, "_generate_structured", generate)
    service.build(db=db, region_codes=["1111010100"])


def test_category_summary_releases_db_connection_before_gemini(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    db = Mock()
    service = GeminiSummaryService()
    monkeypatch.setattr(
        "app.services.gemini_summary_service.settings.GEMINI_API_KEY", "test-key"
    )
    monkeypatch.setattr(
        "app.services.gemini_summary_service.settings.GEMINI_FILE_SEARCH_STORE_NAME",
        "test-store",
    )
    monkeypatch.setattr(
        service,
        "_build_payload",
        lambda **_kwargs: {
            "calculation_version": "test",
            "regions": [
                {
                    "region_code": "1111010100",
                    "region_name": "테스트동",
                    "metrics": [],
                    "demographics_metrics": [],
                }
            ],
        },
    )

    def generate(_prompt: str, _response_model: type) -> GeminiCategorySummaryOutput:
        db.rollback.assert_called_once()
        return GeminiCategorySummaryOutput(
            summaries=[
                GeminiCategorySummaryItem(
                    category_key="noise",
                    summary="소음 부담이 적은 편입니다.",
                    mentioned_metrics=[],
                    data_warning=False,
                )
            ]
        )

    monkeypatch.setattr(service, "_generate_structured", generate)
    service.build_category_summaries(db=db, region_code="1111010100", categories=["noise"])


def test_two_regions_are_allowed_before_gemini_configuration_check(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.services.gemini_summary_service.settings.GEMINI_API_KEY",
        "",
    )
    monkeypatch.setattr(
        "app.services.gemini_summary_service.settings.GEMINI_FILE_SEARCH_STORE_NAME",
        "",
    )

    with pytest.raises(GeminiSummaryError):
        GeminiSummaryService().build(
            db=None,
            region_codes=["1111010100", "1111010200"],
        )


def test_four_regions_are_rejected() -> None:
    with pytest.raises(ValueError, match="1개에서 3개"):
        GeminiSummaryService().build(
            db=None,
            region_codes=["1", "2", "3", "4"],
        )


def test_category_summary_endpoint_supports_selected_categories(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        AnalysisSummaryService,
        "get_region_summaries",
        lambda self, db, region_code, categories: {
            "region_code": region_code,
            "region_name": "테스트동",
            "summary_version": "summary-rules-v1",
            "data_version": "2026.08-percentile-v1",
            "summaries": {
                "traffic": {
                    "summary": "출퇴근 시간대 버스 이용객이 비교적 적은 편이에요.",
                    "mentioned_metrics": ["commute_bus_passenger_density"],
                    "data_warning": False,
                }
            },
            "data_warning": False,
        },
    )

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/regions/ai-summary/categories",
            json={"region_code": "1111010100", "categories": ["traffic"]},
        )

    assert response.status_code == 200
    assert response.json()["summaries"][0]["category_key"] == "traffic"
    assert response.json()["summaries"][0]["summary"]


def test_analysis_summary_endpoint_uses_region_path_and_category_map(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        AnalysisSummaryService,
        "get_region_summaries",
        lambda self, db, region_code, categories: {
            "region_code": region_code,
            "region_name": "신교동",
            "summary_version": "summary-rules-v1",
            "data_version": "2026.08-percentile-v1",
            "summaries": {
                "noise": {
                    "summary": "소음 환경이 안정적인 편입니다.",
                    "mentioned_metrics": ["noise_complaint_count"],
                    "data_warning": False,
                }
            },
            "data_warning": False,
        },
    )

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/regions/1111010200/analysis-summaries",
            json={"categories": ["noise"]},
        )

    assert response.status_code == 200
    assert response.json()["region_code"] == "1111010200"
    assert response.json()["summaries"]["noise"]["summary"]


def test_analysis_summary_endpoint_rejects_housing_category() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/regions/1111010200/analysis-summaries",
            json={"categories": ["housing"]},
        )

    assert response.status_code == 422


def test_comparison_summary_endpoint_requires_two_or_three_regions() -> None:
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/regions/comparison-summary",
            json={"region_codes": ["1111010200"]},
        )

    assert response.status_code == 422


def test_comparison_summary_endpoint_has_explicit_response_shape(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        AnalysisSummaryService,
        "build_comparison",
        lambda self, db, region_codes: {
            "summary_type": "comparison",
            "region_codes": region_codes,
            "summary_version": "summary-rules-v1",
            "data_version": "2026.10-percentile-v3",
            "summary": "두 지역을 비교한 요약입니다.",
            "mentioned_metrics": ["cctv_count"],
            "data_warning": False,
        },
    )

    region_codes = ["1111010200", "1111010300"]
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/regions/comparison-summary",
            json={"region_codes": region_codes},
        )

    assert response.status_code == 200
    assert response.json()["summary_type"] == "comparison"
    assert response.json()["region_codes"] == region_codes
    assert response.json()["summary_version"] == "summary-rules-v1"
    assert response.json()["data_version"] == "2026.10-percentile-v3"


def test_metric_display_names_are_normalized_to_metric_keys() -> None:
    result = GeminiSummaryService._normalize_mentioned_metrics(
        ["출퇴근 시간대 버스 이용 밀도"]
    )

    assert result == ["commute_bus_passenger_density"]


@pytest.mark.parametrize(
    ("top_percent", "direction", "expected"),
    [
        (5, "higher_is_better", "very_high"),
        (20, "higher_is_better", "high"),
        (50, "higher_is_better", "average"),
        (80, "higher_is_better", "low"),
        (95, "higher_is_better", "very_low"),
        (5, "lower_is_better", "very_low"),
        (95, "lower_is_better", "very_high"),
    ],
)
def test_relative_level_is_resolved_before_gemini(
    top_percent: int,
    direction: str,
    expected: str,
) -> None:
    assert GeminiSummaryService._relative_level(top_percent, direction) == expected


def test_summary_language_rejects_technical_terms_and_missing_regions() -> None:
    violations = GeminiSummaryService._summary_violations(
        "청운동은 CCTV 수가 보통 수준입니다.",
        required_region_names=["청운동", "신교동"],
    )

    assert "금지어 'CCTV 수' 사용" in violations
    assert "지역 이름 '신교동' 누락" in violations


def test_category_summary_rejects_omitted_metric_subject() -> None:
    output = GeminiCategorySummaryOutput(
        summaries=[
            GeminiCategorySummaryItem(
                category_key="safety",
                summary="침수 피해가 드문 편이지만, 다소 부족한 편입니다.",
                mentioned_metrics=["flood_event_count", "cctv_count"],
                data_warning=False,
            )
        ]
    )

    violations = GeminiSummaryService._category_summary_violations(
        output=output,
        category_input=[
            {
                "category_key": "safety",
                "metrics": [
                    {"metric_key": "flood_event_count"},
                    {"metric_key": "cctv_count"},
                ],
            }
        ],
    )

    assert "'safety' 요약에서 'cctv_count' 대상 누락" in violations


def test_category_summary_accepts_one_sentence_with_all_metric_subjects() -> None:
    output = GeminiCategorySummaryOutput(
        summaries=[
            GeminiCategorySummaryItem(
                category_key="safety",
                summary="침수 피해가 드문 편이지만, CCTV가 다소 부족한 편입니다.",
                mentioned_metrics=["flood_event_count", "cctv_count"],
                data_warning=False,
            )
        ]
    )

    violations = GeminiSummaryService._category_summary_violations(
        output=output,
        category_input=[
            {
                "category_key": "safety",
                "metrics": [
                    {"metric_key": "flood_event_count"},
                    {"metric_key": "cctv_count"},
                ],
            }
        ],
    )

    assert violations == []


@pytest.mark.parametrize(
    "summary",
    [
        "20세 미만 거주자는 평범한 수준입니다고 40·50대도 평범한 수준입니다.",
        "20·30대 거주자는 비슷한 편입니다와 80대 이상도 비슷한 편입니다.",
        "버스 이용은 평범한 수준입니다, 지하철 접근성도 평범한 수준입니다.",
    ],
)
def test_summary_language_rejects_sentence_ending_in_middle_clause(
    summary: str,
) -> None:
    violations = GeminiSummaryService._summary_violations(summary)

    assert "종결어미 '입니다'를 중간 절에 사용" in violations


@pytest.mark.parametrize(
    ("summary", "expected"),
    [
        (
            "20세 미만은 평범한 수준입니다고 40·50대도 평범한 수준입니다.",
            "20세 미만은 평범한 수준이고 40·50대도 평범한 수준입니다.",
        ),
        (
            "20·30대는 비슷한 편입니다와 80대 이상도 비슷한 편입니다.",
            "20·30대는 비슷한 편이고 80대 이상도 비슷한 편입니다.",
        ),
        (
            "버스 이용은 평범한 수준입니다, 지하철 접근성도 평범한 수준입니다.",
            "버스 이용은 평범한 수준이고 지하철 접근성도 평범한 수준입니다.",
        ),
        (
            "CCTV가 잘 갖춰진 편입니다만 침수 피해에 주의가 필요합니다.",
            "CCTV가 잘 갖춰진 편이지만 침수 피해에 주의가 필요합니다.",
        ),
        (
            "버스 이용은 평범한 수준입니다 및 지하철 접근성도 평범한 수준입니다.",
            "버스 이용은 평범한 수준이고 지하철 접근성도 평범한 수준입니다.",
        ),
        (
            "생활 편의시설은 평범한 수준입니다과 의료시설도 평범한 수준입니다.",
            "생활 편의시설은 평범한 수준이고 의료시설도 평범한 수준입니다.",
        ),
    ],
)
def test_summary_grammar_repair_preserves_meaning(
    summary: str,
    expected: str,
) -> None:
    repaired = GeminiSummaryService.repair_summary_grammar(summary)

    assert repaired == expected
    assert GeminiSummaryService._summary_violations(repaired) == []


def test_summary_grammar_repair_combines_repeated_qualitative_level() -> None:
    summary = (
        "출퇴근 시간대 버스 이용은 평범한 수준입니다와 같이 "
        "지하철 접근성은 평범한 수준입니다."
    )

    repaired = GeminiSummaryService.repair_summary_grammar(
        summary,
        metric_phrases=[
            "출퇴근 시간대 버스 이용은 평범한 수준입니다.",
            "지하철 접근성은 평범한 수준입니다.",
        ],
    )

    assert repaired == (
        "출퇴근 시간대 버스 이용과 지하철 접근성은 평범한 수준입니다."
    )
    assert GeminiSummaryService._summary_violations(repaired) == []


def test_summary_grammar_repair_combines_repeated_level_after_comma() -> None:
    repaired = GeminiSummaryService.repair_summary_grammar(
        "생활 편의시설이 다소 부족한 편이며, "
        "식당도 다소 부족한 편입니다.",
        metric_phrases=[
            "생활 편의시설이 다소 부족한 편입니다.",
            "식당이 다소 부족한 편입니다.",
        ],
    )

    assert repaired == "생활 편의시설과 식당이 다소 부족한 편입니다."


def test_summary_grammar_repair_combines_three_repeated_levels() -> None:
    summary = (
        "80대 이상 거주자는 평범한 수준입니다와 "
        "20·30대 거주자는 평범한 수준입니다 및 "
        "외국인 거주자는 평범한 수준입니다."
    )

    repaired = GeminiSummaryService.repair_summary_grammar(
        summary,
        metric_phrases=[
            "80대 이상 거주자는 평범한 수준입니다.",
            "20·30대 거주자는 평범한 수준입니다.",
            "외국인 거주자는 평범한 수준입니다.",
        ],
    )

    assert repaired == (
        "80대 이상 거주자, 20·30대 거주자와 "
        "외국인 거주자는 평범한 수준입니다."
    )


def test_demographics_summary_uses_at_most_two_features() -> None:
    summary = GeminiSummaryService.compose_demographics_summary(
        [
            "80대 이상이 적게 거주하는 편입니다.",
            "20세 미만이 적게 거주하는 편입니다.",
            "60·70대가 적게 거주하는 편입니다.",
        ]
    )

    assert summary == (
        "80대 이상과 20세 미만이 적게 거주하는 편입니다."
    )
    assert "60·70대" not in summary


def test_demographics_selects_one_high_and_one_low_age_group() -> None:
    candidates = [
        (
            Decimal("4"),
            {
                "metric_key": "population_age_20_39_ratio",
                "level": "very_high",
                "display_value": 42.0,
                "is_zero": False,
            },
        ),
        (
            Decimal("12"),
            {
                "metric_key": "population_foreign_ratio",
                "level": "high",
                "display_value": 60.0,
                "is_zero": False,
            },
        ),
        (
            Decimal("91"),
            {
                "metric_key": "population_age_80_plus_ratio",
                "level": "very_low",
                "display_value": 5.0,
                "is_zero": False,
            },
        ),
        (
            Decimal("50"),
            {
                "metric_key": "population_age_40_59_ratio",
                "level": "average",
                "display_value": 30.0,
                "is_zero": False,
            },
        ),
    ]

    selected = GeminiSummaryService._select_demographics_metrics(candidates)

    assert [item["metric_key"] for item in selected] == [
        "population_age_20_39_ratio",
        "population_age_80_plus_ratio",
        "population_foreign_ratio",
    ]
    assert [item["level"] for item in selected[:2]] == ["high", "low"]
    assert selected[2]["phrase"] == (
        "다른 지역에 비해 외국인이 많이 거주하는 편이에요."
    )


@pytest.mark.parametrize(
    ("foreign_ratio", "expected"),
    [
        (Decimal("0.94"), None),
        (
            Decimal("0.95"),
            "다른 지역에 비해 외국인이 조금 더 거주하는 편이에요.",
        ),
        (
            Decimal("2.94"),
            "다른 지역에 비해 외국인이 조금 더 거주하는 편이에요.",
        ),
        (
            Decimal("2.95"),
            "다른 지역에 비해 외국인이 많이 거주하는 편이에요.",
        ),
    ],
)
def test_foreign_resident_phrase_uses_rounded_absolute_ratio(
    foreign_ratio: Decimal,
    expected: str | None,
) -> None:
    rounded = round_population_ratio(foreign_ratio)

    assert GeminiSummaryService._foreign_resident_phrase(rounded) == expected


def test_demographics_summary_adds_foreign_distribution_after_age_summary() -> None:
    summary = GeminiSummaryService.compose_demographics_summary(
        [
            "20·30대가 많이 거주하는 편이에요.",
            "80대 이상이 적게 거주하는 편이에요.",
            "다른 지역에 비해 외국인이 조금 더 거주하는 편이에요.",
        ]
    )

    assert summary == (
        "20·30대가 많이 거주하는 편이고 80대 이상이 적게 거주하는 편이에요. "
        "다른 지역에 비해 외국인이 조금 더 거주하는 편이에요."
    )


def test_demographics_uses_balanced_sentence_when_all_ages_are_average() -> None:
    candidates = [
        (
            Decimal("50"),
            {
                "metric_key": "population_age_20_39_ratio",
                "level": "average",
                "display_value": 30.0,
                "is_zero": False,
            },
        )
    ]

    selected = GeminiSummaryService._select_demographics_metrics(candidates)

    assert selected == []
    assert GeminiSummaryService.compose_demographics_summary([]) == (
        "특정 연령대가 두드러지지 않고 조화로워요."
    )


@pytest.mark.parametrize(
    ("metric_key", "expected"),
    [
        (
            "noise_complaint_count",
            "소음과 관련된 사소한 불편이 있을 수 있어요.",
        ),
        (
            "cctv_count",
            "CCTV 개수는 보통 수준이에요.",
        ),
        ("flood_event_count", "침수 피해는 보통 수준이에요."),
        (
            "convenience_facility_count",
            "생활 편의시설은 보통 수준이에요.",
        ),
        (
            "commute_bus_passenger_density",
            "출퇴근 시간대 버스 이용객은 보통 수준이에요.",
        ),
        (
            "subway_accessibility_score",
            "지하철 접근성은 보통 수준이에요.",
        ),
    ],
)
def test_average_metric_uses_category_specific_language(
    metric_key: str,
    expected: str,
) -> None:
    assert GeminiSummaryService._metric_phrase(
        metric_key,
        "average",
        False,
    ) == expected


def test_safety_average_summary_uses_requested_sentence() -> None:
    summary = GeminiSummaryService.compose_category_summary(
        "safety",
        [
            {
                "metric_key": "cctv_count",
                "level": "average",
                "phrase": GeminiSummaryService._metric_phrase(
                    "cctv_count", "average", False
                ),
            },
            {
                "metric_key": "flood_event_count",
                "level": "average",
                "phrase": GeminiSummaryService._metric_phrase(
                    "flood_event_count", "average", False
                ),
            },
        ],
    )

    assert summary == (
        "침수 피해와 CCTV 개수는 모두 보통 수준이에요."
    )


def test_traffic_summary_uses_bus_passenger_keyword() -> None:
    summary = GeminiSummaryService.compose_category_summary(
        "traffic",
        [
            {
                "metric_key": "subway_accessibility_score",
                "level": "average",
                "phrase": "지하철 접근성은 보통 수준이에요.",
            },
            {
                "metric_key": "commute_bus_passenger_density",
                "level": "average",
                "phrase": GeminiSummaryService._metric_phrase(
                    "commute_bus_passenger_density", "average", False
                ),
            },
        ],
    )

    assert summary == (
        "지하철 접근성은 보통 수준이고 "
        "출퇴근 시간대 버스 이용객은 보통 수준이에요."
    )


@pytest.mark.parametrize(
    ("density", "top_percent", "expected_tier", "expected_phrase"),
    [
        (
            "1000", "100", "very_congested",
            "출퇴근 시간대 버스 이용객이 많아 매우 혼잡해요.",
        ),
        (
            "300", "70", "congested",
            "출퇴근 시간대 버스 이용객이 많아 혼잡해요.",
        ),
        (
            "150", "60", "slightly_penalized",
            "출퇴근 시간대 버스 이용객은 많은 편이에요.",
        ),
        (
            "80", "40", "not_congested",
            "출퇴근 시간대 버스 이용객 수는 보통 수준이지만 혼잡하지는 않아요.",
        ),
        (
            "20", "10", "quiet",
            "출퇴근 시간대 버스 이용객 수가 적고 한적해요.",
        ),
    ],
)
def test_traffic_summary_uses_actual_bus_penalty_and_subway_first(
    density: str,
    top_percent: str,
    expected_tier: str,
    expected_phrase: str,
) -> None:
    tier = GeminiSummaryService._bus_congestion_tier(
        density=Decimal(density),
        top_percent=Decimal(top_percent),
        p50=Decimal("100"),
        p90=Decimal("1000"),
    )
    assert tier == expected_tier
    bus_phrase = GeminiSummaryService._metric_phrase(
        "commute_bus_passenger_density",
        "average",
        False,
        bus_congestion_tier=tier,
    )
    assert bus_phrase == expected_phrase
    summary = GeminiSummaryService.compose_category_summary(
        "traffic",
        [
            {
                "metric_key": "commute_bus_passenger_density",
                "level": "average",
                "phrase": bus_phrase,
                "bus_congestion_tier": tier,
            },
            {
                "metric_key": "subway_accessibility_score",
                "level": "high",
                "phrase": "지하철 접근성이 좋은 편이에요.",
            },
        ],
    )
    connector = (
        "좋은 편이지만" if tier in {
            "slightly_penalized", "congested", "very_congested"
        }
        else "좋은 편이고"
    )
    combined_bus_phrase = expected_phrase.replace(
        "보통 수준이지만 혼잡하지는 않아요.",
        "보통 수준이라 혼잡하지는 않아요.",
    )
    assert summary == f"지하철 접근성이 {connector} {combined_bus_phrase}"
    assert summary.count(".") == 1


@pytest.mark.parametrize(
    ("subway_level", "subway_phrase", "when_bus_negative", "otherwise"),
    [
        (
            "high", "지하철 접근성이 좋은 편이에요.",
            "지하철 접근성이 좋은 편이지만",
            "지하철 접근성이 좋은 편이고",
        ),
        (
            "average", "지하철 접근성은 보통 수준이에요.",
            "지하철 접근성은 보통 수준이지만",
            "지하철 접근성은 보통 수준이고",
        ),
        (
            "low", "지하철 이용이 다소 제한적인 지역이에요.",
            "지하철 이용이 다소 제한적이고",
            "지하철 이용이 다소 제한적이지만",
        ),
    ],
)
@pytest.mark.parametrize(
    ("bus_tier", "bus_phrase"),
    [
        ("very_congested", "출퇴근 시간대 버스 이용객이 많아 매우 혼잡해요."),
        ("congested", "출퇴근 시간대 버스 이용객이 많아 혼잡해요."),
        ("slightly_penalized", "출퇴근 시간대 버스 이용객은 많은 편이에요."),
        (
            "not_congested",
            "출퇴근 시간대 버스 이용객 수는 보통 수준이라 혼잡하지는 않아요.",
        ),
        ("quiet", "출퇴근 시간대 버스 이용객 수가 적고 한적해요."),
    ],
)
def test_all_fifteen_traffic_sentences_are_single_sentences(
    subway_level: str,
    subway_phrase: str,
    when_bus_negative: str,
    otherwise: str,
    bus_tier: str,
    bus_phrase: str,
) -> None:
    is_bus_negative = bus_tier in {
        "slightly_penalized", "congested", "very_congested"
    }
    expected_first_clause = when_bus_negative if is_bus_negative else otherwise
    summary = GeminiSummaryService.compose_category_summary(
        "traffic",
        [
            {
                "metric_key": "commute_bus_passenger_density",
                "level": "average",
                "phrase": GeminiSummaryService._metric_phrase(
                    "commute_bus_passenger_density",
                    "average",
                    False,
                    bus_congestion_tier=bus_tier,
                ),
                "bus_congestion_tier": bus_tier,
            },
            {
                "metric_key": "subway_accessibility_score",
                "level": subway_level,
                "phrase": subway_phrase,
            },
        ],
    )

    assert summary == f"{expected_first_clause} {bus_phrase}"
    assert summary.count(".") == 1


@pytest.mark.parametrize(
    ("pressure", "expected"),
    [
        ("0", "not_congested"),
        ("29.99", "slightly_penalized"),
        ("30", "congested"),
        ("69.99", "congested"),
        ("70", "very_congested"),
    ],
)
def test_bus_congestion_penalty_boundaries(
    monkeypatch: pytest.MonkeyPatch,
    pressure: str,
    expected: str,
) -> None:
    monkeypatch.setattr(
        TrafficScoreCalculator,
        "bus_pressure_score",
        staticmethod(lambda density, p50, p90: Decimal(pressure)),
    )
    assert GeminiSummaryService._bus_congestion_tier(
        density=Decimal("100"),
        top_percent=Decimal("40"),
        p50=Decimal("100"),
        p90=Decimal("1000"),
    ) == expected


def test_no_bus_penalty_uses_bottom_quartile_boundary() -> None:
    assert GeminiSummaryService._bus_congestion_tier(
        density=Decimal("80"),
        top_percent=Decimal("25"),
        p50=Decimal("100"),
        p90=Decimal("1000"),
    ) == "quiet"
    assert GeminiSummaryService._bus_congestion_tier(
        density=Decimal("80"),
        top_percent=Decimal("25.01"),
        p50=Decimal("100"),
        p90=Decimal("1000"),
    ) == "not_congested"


def test_convenience_summary_uses_qualitative_facility_phrases() -> None:
    summary = GeminiSummaryService.compose_category_summary(
        "convenience",
        [
            {
                "metric_key": "education_leisure_facility_count",
                "level": "low",
                "phrase": GeminiSummaryService._metric_phrase(
                    "education_leisure_facility_count",
                    "low",
                    False,
                ),
            },
            {
                "metric_key": "convenience_facility_count",
                "level": "average",
                "phrase": GeminiSummaryService._metric_phrase(
                    "convenience_facility_count",
                    "average",
                    False,
                ),
            },
        ],
    )

    assert summary == (
        "생활 편의시설은 보통 수준이지만, "
        "여가·교육시설이 다소 부족한 편이에요."
    )


@pytest.mark.parametrize(
    ("construction_level", "complaint_level", "expected"),
    [
        (
            "low",
            "high",
            "대규모 공사의 영향을 덜 받는 지역이지만 "
            "소음과 관련된 불편이 자주 나타나는 편이에요.",
        ),
        (
            "high",
            "low",
            "대규모 공사의 영향을 받기 쉬운 지역이지만 "
            "소음과 관련된 불편이 적은 편이에요.",
        ),
        (
            "low",
            "low",
            "대규모 공사의 영향을 덜 받는 지역이고 "
            "소음과 관련된 불편이 적은 편이에요.",
        ),
        (
            "high",
            "high",
            "대규모 공사의 영향을 받기 쉬운 지역이고 "
            "소음과 관련된 불편이 자주 나타나는 편이에요.",
        ),
    ],
)
def test_noise_summary_uses_contrast_only_for_opposite_directions(
    construction_level: str,
    complaint_level: str,
    expected: str,
) -> None:
    metrics = [
        {
            "metric_key": "noise_construction_site_count",
            "level": construction_level,
            "is_zero": False,
            "phrase": GeminiSummaryService._metric_phrase(
                "noise_construction_site_count",
                construction_level,
                False,
            ),
        },
        {
            "metric_key": "noise_complaint_count",
            "level": complaint_level,
            "is_zero": False,
            "phrase": GeminiSummaryService._metric_phrase(
                "noise_complaint_count",
                complaint_level,
                False,
            ),
        },
    ]

    assert GeminiSummaryService.compose_category_summary("noise", metrics) == expected


def test_average_metric_is_treated_as_a_distinct_stage() -> None:
    metrics = [
        {
            "metric_key": "noise_construction_site_count",
            "level": "average",
            "is_zero": False,
        },
        {
            "metric_key": "noise_complaint_count",
            "level": "high",
            "is_zero": False,
        },
    ]

    assert GeminiSummaryService._has_contrasting_metrics(metrics)


@pytest.mark.parametrize(
    ("category_key", "metrics", "expected"),
    [
        (
            "safety",
            [
                ("cctv_count", "low"),
                ("flood_event_count", "low"),
            ],
            "침수 피해가 드문 편이지만 CCTV가 다소 부족한 편이에요.",
        ),
        (
            "convenience",
            [
                ("medical_facility_count", "low"),
                ("convenience_facility_count", "high"),
            ],
            "생활 편의시설이 잘 갖춰진 편이지만, "
            "의료시설이 다소 부족한 편이에요.",
        ),
        (
            "traffic",
            [
                ("subway_accessibility_score", "high"),
                ("commute_bus_passenger_density", "high"),
            ],
            "지하철 접근성이 좋은 편이지만 "
            "출퇴근 시간대 버스 이용객이 많은 편이에요.",
        ),
    ],
)
def test_all_evaluative_categories_use_contrast_for_opposite_directions(
    category_key: str,
    metrics: list[tuple[str, str]],
    expected: str,
) -> None:
    category_metrics = [
        {
            "metric_key": metric_key,
            "level": level,
            "is_zero": False,
            "phrase": GeminiSummaryService._metric_phrase(
                metric_key,
                level,
                False,
            ),
        }
        for metric_key, level in metrics
    ]

    assert (
        GeminiSummaryService.compose_category_summary(
            category_key,
            category_metrics,
        )
        == expected
    )


def test_low_bus_density_and_high_subway_access_are_both_positive() -> None:
    metrics = [
        {
            "metric_key": "subway_accessibility_score",
            "level": "high",
            "is_zero": False,
            "phrase": GeminiSummaryService._metric_phrase(
                "subway_accessibility_score", "high", False
            ),
        },
        {
            "metric_key": "commute_bus_passenger_density",
            "level": "low",
            "is_zero": False,
            "phrase": GeminiSummaryService._metric_phrase(
                "commute_bus_passenger_density", "low", False
            ),
        },
    ]

    assert GeminiSummaryService.compose_category_summary("traffic", metrics) == (
        "지하철 접근성이 좋은 편이고 "
        "출퇴근 시간대 버스 이용객이 비교적 적은 편이에요."
    )


def test_comparison_summary_requires_selected_difference_sentence() -> None:
    required = "사직동은 나머지 동에 비해 안전에 조금 더 주의가 필요합니다."

    violations = GeminiSummaryService._summary_violations(
        "청운동, 신교동, 사직동은 안전 측면에서 비슷한 편입니다.",
        required_region_names=["청운동", "신교동", "사직동"],
        required_difference_sentence=required,
    )

    assert "지역 간 차이 문장 누락" in violations


def test_comparison_summary_rejects_an_extra_sentence() -> None:
    required = (
        "청운동과 신교동은 생활 편의시설 접근성이 좋습니다. "
        "궁정동은 나머지 동에 비해 생활 편의시설이 상대적으로 부족합니다."
    )

    violations = GeminiSummaryService._summary_violations(
        required + " 세 지역의 생활 편의가 다소 부족합니다.",
        required_summary=required,
    )

    assert "지정되지 않은 비교 문장 추가 또는 문장 순서 변경" in violations


def test_comparison_payload_selects_largest_regional_difference() -> None:
    regions = [
        {
            "region_name": "청운동",
            "categories": [
                {
                    "category_key": "safety",
                    "comparison_percentile": 20.0,
                },
                {
                    "category_key": "convenience",
                    "comparison_percentile": 45.0,
                },
            ],
        },
        {
            "region_name": "신교동",
            "categories": [
                {
                    "category_key": "safety",
                    "comparison_percentile": 25.0,
                },
                {
                    "category_key": "convenience",
                    "comparison_percentile": 50.0,
                },
            ],
        },
        {
            "region_name": "사직동",
            "categories": [
                {
                    "category_key": "safety",
                    "comparison_percentile": 80.0,
                },
                {
                    "category_key": "convenience",
                    "comparison_percentile": 55.0,
                },
            ],
        },
    ]

    result = GeminiSummaryService._required_difference(regions)

    assert result == {
        "category_key": "safety",
        "focus_subject": "사직동",
        "context_sentence": (
            "청운동과 신교동은 안전 측면에서 비슷한 편이에요."
        ),
        "sentence": (
            "사직동은 나머지 동에 비해 안전에 조금 더 주의가 필요해요."
        ),
        "additive_sentence": (
            "안전 측면에서도 나머지 동보다 조금 더 주의가 필요해요."
        ),
        "common_sentences": [],
    }


def test_comparison_payload_exposes_categories_for_comprehensive_summary() -> None:
    regions = []
    for name, safety, convenience in (
        ("청운동", 20.0, 45.0),
        ("신교동", 25.0, 50.0),
        ("사직동", 80.0, 55.0),
    ):
        regions.append(
            {
                "region_code": name,
                "region_name": name,
                "categories": [
                    {
                        "category_key": "safety",
                        "level": "average",
                        "comparison_percentile": safety,
                    },
                    {
                        "category_key": "convenience",
                        "level": "average",
                        "comparison_percentile": convenience,
                    },
                ],
                "metrics": [],
                "population_highlight": None,
            }
        )

    result = GeminiSummaryService._build_comparison_payload({"regions": regions})

    assert all(
        [category["category_key"] for category in region["categories"]]
        == ["safety", "convenience"]
        for region in result["regions"]
    )


def test_convenience_comparison_uses_facility_access_language() -> None:
    regions = [
        {
            "region_name": name,
            "categories": [
                {
                    "category_key": "convenience",
                    "comparison_percentile": percentile,
                }
            ],
        }
        for name, percentile in (
            ("청운동", 20.0),
            ("신교동", 25.0),
            ("궁정동", 80.0),
        )
    ]

    result = GeminiSummaryService._required_difference(regions)

    assert result["context_sentence"] is None
    assert result["sentence"] == (
        "궁정동에 비해 청운동과 신교동은 생활 편의시설 접근성이 좋아요."
    )


def test_population_phrase_uses_natural_particle() -> None:
    assert (
        GeminiSummaryService._metric_phrase(
            "population_age_40_59_ratio",
            "low",
            False,
        )
        == "40·50대가 적게 거주하는 편이에요."
    )
