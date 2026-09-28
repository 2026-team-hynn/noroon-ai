import pytest

from app.services.gemini_summary_service import (
    GeminiSummaryError,
    GeminiSummaryService,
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
        GeminiSummaryService,
        "build_category_summaries",
        lambda self, db, region_code, categories: {
            "region_code": region_code,
            "region_name": "테스트동",
            "data_version": "2026.08-percentile-v1",
            "summaries": {"traffic": {
                "summary": "출퇴근 시간대 버스 이용이 활발한 편입니다.",
                "mentioned_metrics": ["commute_bus_passenger_density"],
                "data_warning": False,
            }},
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
        GeminiSummaryService,
        "build_category_summaries",
        lambda self, db, region_code, categories: {
            "region_code": region_code,
            "region_name": "신교동",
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
        GeminiSummaryService,
        "build",
        lambda self, db, region_codes: type(
            "Summary",
            (),
            {
                "summary": "두 지역을 비교한 요약입니다.",
                "mentioned_metrics": ["cctv_count"],
                "data_warning": False,
            },
        )(),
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


def test_metric_display_names_are_normalized_to_metric_keys() -> None:
    result = GeminiSummaryService._normalize_mentioned_metrics(
        ["출퇴근 시간대 버스 이용 밀도"]
    )

    assert result == ["commute_bus_passenger_density"]
