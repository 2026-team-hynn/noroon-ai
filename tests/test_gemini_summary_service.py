import pytest

from app.services.gemini_summary_service import (
    GeminiCategorySummaryItem,
    GeminiCategorySummaryOutput,
    GeminiSummaryError,
    GeminiSummaryService,
)
from app.services.analysis_summary_snapshot_service import (
    AnalysisSummarySnapshotService,
)
from fastapi.testclient import TestClient
from app.main import app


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
        AnalysisSummarySnapshotService,
        "get_region_summaries",
        lambda self, db, region_code, categories: {
            "region_code": region_code,
            "region_name": "테스트동",
            "snapshot_version": "2026.10-summary-v1",
            "data_version": "2026.08-percentile-v1",
            "summaries": {
                "traffic": {
                    "summary": "출퇴근 시간대 버스 이용이 활발한 편입니다.",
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
        AnalysisSummarySnapshotService,
        "get_region_summaries",
        lambda self, db, region_code, categories: {
            "region_code": region_code,
            "region_name": "신교동",
            "snapshot_version": "2026.10-summary-v1",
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
        AnalysisSummarySnapshotService,
        "build_comparison",
        lambda self, db, region_codes: {
            "summary_type": "comparison",
            "region_codes": region_codes,
            "snapshot_version": "2026.10-summary-v1",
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
    assert response.json()["snapshot_version"] == "2026.10-summary-v1"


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

    assert "금지어 '보통' 사용" in violations
    assert "금지어 'CCTV 수' 사용" in violations
    assert "지역 이름 '신교동' 누락" in violations


def test_category_summary_rejects_omitted_metric_subject() -> None:
    output = GeminiCategorySummaryOutput(
        summaries=[
            GeminiCategorySummaryItem(
                category_key="safety",
                summary="침수 피해가 드문 편이며, 다소 부족한 편입니다.",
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
                summary="침수 피해가 드문 편이며, CCTV가 다소 부족한 편입니다.",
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
            "20세 미만은 평범한 수준이며 40·50대도 평범한 수준입니다.",
        ),
        (
            "20·30대는 비슷한 편입니다와 80대 이상도 비슷한 편입니다.",
            "20·30대는 비슷한 편이며 80대 이상도 비슷한 편입니다.",
        ),
        (
            "버스 이용은 평범한 수준입니다, 지하철 접근성도 평범한 수준입니다.",
            "버스 이용은 평범한 수준이며 지하철 접근성도 평범한 수준입니다.",
        ),
        (
            "CCTV가 잘 갖춰진 편입니다만 침수 피해에 주의가 필요합니다.",
            "CCTV가 잘 갖춰진 편이지만 침수 피해에 주의가 필요합니다.",
        ),
        (
            "버스 이용은 평범한 수준입니다 및 지하철 접근성도 평범한 수준입니다.",
            "버스 이용은 평범한 수준이며 지하철 접근성도 평범한 수준입니다.",
        ),
        (
            "생활 편의시설은 평범한 수준입니다과 의료시설도 평범한 수준입니다.",
            "생활 편의시설은 평범한 수준이며 의료시설도 평범한 수준입니다.",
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
        "context_sentence": (
            "청운동과 신교동은 안전 측면에서 비슷한 편입니다."
        ),
        "sentence": (
            "사직동은 나머지 동에 비해 안전에 조금 더 주의가 필요합니다."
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
        "궁정동에 비해 청운동과 신교동은 생활 편의시설 접근성이 좋습니다."
    )


def test_population_phrase_uses_natural_particle() -> None:
    assert (
        GeminiSummaryService._metric_phrase(
            "population_age_40_59_ratio",
            "low",
            False,
        )
        == "40·50대가 적게 거주하는 편입니다."
    )
