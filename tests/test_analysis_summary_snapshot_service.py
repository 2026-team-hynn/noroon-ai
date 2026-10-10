from types import SimpleNamespace

from app.models.region_analysis_summary_snapshot import (
    RegionAnalysisSummarySnapshot,
)
from app.services.analysis_summary_snapshot_service import (
    AnalysisSummarySnapshotService,
)
from app.services.gemini_summary_service import GeminiSummaryService


def _summary(
    category_key: str,
    percentile: float,
    metric_key: str,
) -> dict:
    return {
        "summary": f"{category_key} 예시 문장입니다.",
        "level": "average",
        "comparison_percentile": percentile,
        "sentence_key": f"{category_key}_average",
        "metric_states": [
            {
                "metric_key": metric_key,
                "level": "average",
                "comparison_percentile": percentile,
                "phrase": "평범한 수준입니다.",
            }
        ],
        "mentioned_metrics": [metric_key],
        "data_warning": False,
    }


def _summaries(offset: float = 0) -> dict:
    return {
        "noise": _summary(
            "noise",
            10 + offset,
            "noise_complaint_count",
        ),
        "safety": _summary("safety", 20 + offset, "cctv_count"),
        "convenience": _summary(
            "convenience",
            30 + offset,
            "convenience_facility_count",
        ),
        "traffic": _summary(
            "traffic",
            40 + offset,
            "subway_accessibility_score",
        ),
        "demographics": _summary(
            "demographics",
            50 + offset,
            "population_age_40_59_ratio",
        ),
    }


def test_snapshot_categories_exclude_housing() -> None:
    assert "housing" not in AnalysisSummarySnapshotService.CATEGORY_KEYS
    assert "housing" not in GeminiSummaryService.DEFAULT_CATEGORY_KEYS


def test_snapshot_validation_accepts_five_categories() -> None:
    snapshot = RegionAnalysisSummarySnapshot(
        summaries_json=_summaries(),
    )

    assert AnalysisSummarySnapshotService.validate_snapshot(snapshot) == []


def test_snapshot_validation_rejects_housing_category() -> None:
    summaries = _summaries()
    summaries["housing"] = _summary(
        "housing",
        50,
        "housing_monthly_rent",
    )
    snapshot = RegionAnalysisSummarySnapshot(summaries_json=summaries)

    assert "카테고리 구성이 올바르지 않습니다." in (
        AnalysisSummarySnapshotService.validate_snapshot(snapshot)
    )


def test_comparison_selects_largest_two_category_differences() -> None:
    service = AnalysisSummarySnapshotService()
    regions = [
        {
            "snapshot": SimpleNamespace(summaries_json=_summaries(offset)),
        }
        for offset in (0, 10, 30)
    ]

    candidates = service._comparison_candidates(regions)

    assert len(candidates) == 4
    assert all(spread == 30 for spread, _ in candidates)
    assert [category for _, category in candidates[:2]] == [
        "safety",
        "convenience",
    ]


def test_metric_fallback_uses_snapshot_metric_states() -> None:
    first = _summaries()
    second = _summaries()
    for category in first.values():
        category["comparison_percentile"] = 50
    for category in second.values():
        category["comparison_percentile"] = 50
    first["traffic"]["metric_states"][0]["comparison_percentile"] = 10
    second["traffic"]["metric_states"][0]["comparison_percentile"] = 90
    regions = [
        {
            "region_name": "청운동",
            "snapshot": SimpleNamespace(summaries_json=first),
        },
        {
            "region_name": "신교동",
            "snapshot": SimpleNamespace(summaries_json=second),
        },
    ]

    result = AnalysisSummarySnapshotService._metric_fallback_sentence(regions)

    assert result == (
        "청운동은 신교동에 비해 지하철 접근성이 좋습니다.",
        "subway_accessibility_score",
    )
