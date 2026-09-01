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
            "summaries": [{
                "category_key": "traffic",
                "title": "교통",
                "available": False,
                "summary": "지하철 이용가능 호선 수 데이터가 없습니다.",
                "mentioned_metrics": [],
                "data_warning": True,
            }],
        },
    )

    response = TestClient(app).post(
        "/api/v1/regions/ai-summary/categories",
        json={"region_code": "1111010100", "categories": ["traffic"]},
    )

    assert response.status_code == 200
    assert response.json()["summaries"][0]["available"] is False
