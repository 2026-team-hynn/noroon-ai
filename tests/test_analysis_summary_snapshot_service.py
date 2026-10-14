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
        "청운동은 신교동에 비해 지하철 접근성이 좋아요.",
        "subway_accessibility_score",
    )


def test_no_difference_sentence_returns_comparison_instead_of_error() -> None:
    regions = [
        {"region_name": "오곡동"},
        {"region_name": "오쇠동"},
    ]

    result = AnalysisSummarySnapshotService._no_difference_sentence(regions)

    assert result == "오곡동과 오쇠동은 주요 생활 특성이 전반적으로 비슷해요."


def test_comparison_with_identical_snapshots_returns_fallback_summary() -> None:
    snapshots = [
        SimpleNamespace(
            region_code=region_code,
            snapshot_version="2026.10-summary-v14",
            summaries_json=_summaries(),
            data_warning=False,
        )
        for region_code in ("1150011200", "1150011300")
    ]
    regions = [
        SimpleNamespace(region_code="1150011200", region_name="오곡동"),
        SimpleNamespace(region_code="1150011300", region_name="오쇠동"),
    ]

    class FakeQuery:
        def filter(self, *_args):
            return self

        def all(self):
            return regions

    class FakeDb:
        def query(self, *_args):
            return FakeQuery()

    service = AnalysisSummarySnapshotService()
    service.repository = SimpleNamespace(
        get_active_snapshots=lambda _db, _codes: snapshots
    )

    result = service.build_comparison(
        FakeDb(),
        ["1150011200", "1150011300"],
    )

    assert result["summary_type"] == "comparison"
    assert result["summary"].startswith(
        "오곡동과 오쇠동은 주요 생활 특성이 전반적으로 비슷해요."
    )
    assert "앞서 설명한 공통 특성" not in result["summary"]
    assert not result["summary"].endswith("\n")


def test_comparison_with_category_difference_keeps_region_paragraphs() -> None:
    snapshots = [
        SimpleNamespace(
            region_code="1111010100",
            snapshot_version="2026.10-summary-v14",
            summaries_json=_summaries(0),
            data_warning=False,
        ),
        SimpleNamespace(
            region_code="1111010200",
            snapshot_version="2026.10-summary-v14",
            summaries_json=_summaries(10),
            data_warning=False,
        ),
    ]
    regions = [
        SimpleNamespace(region_code="1111010100", region_name="청운동"),
        SimpleNamespace(region_code="1111010200", region_name="신교동"),
    ]

    class FakeQuery:
        def filter(self, *_args):
            return self

        def all(self):
            return regions

    class FakeDb:
        def query(self, *_args):
            return FakeQuery()

    service = AnalysisSummarySnapshotService()
    service.repository = SimpleNamespace(
        get_active_snapshots=lambda _db, _codes: snapshots
    )

    result = service.build_comparison(
        FakeDb(),
        ["1111010100", "1111010200"],
    )

    assert "청운동은 앞서 설명한 공통 특성을 보여요." in result["summary"]
    assert "신교동은 앞서 설명한 공통 특성을 보여요." in result["summary"]


def test_repeated_comparison_subject_uses_additive_sentence() -> None:
    difference = {
        "focus_subject": "사직동",
        "sentence": (
            "사직동은 다른 두 동에 비해 생활 편의시설 접근성이 좋아요."
        ),
        "additive_sentence": (
            "생활 편의시설 접근성도 다른 두 동보다 좋아요."
        ),
    }

    assert AnalysisSummarySnapshotService._select_comparison_sentence(
        difference,
        previous_focus_subject="사직동",
    ) == "생활 편의시설 접근성도 다른 두 동보다 좋아요."


def test_comprehensive_summary_uses_requested_line_breaks() -> None:
    result = AnalysisSummarySnapshotService._format_comprehensive_summary(
        "핵심 비교 문단이에요.",
        "세 동의 공통 특성 문단이에요.",
        [
            "청운동 종합 문단이에요.",
            "신교동 종합 문단이에요.",
            "사직동 종합 문단이에요.",
        ],
    )

    assert result == (
        "핵심 비교 문단이에요.\n"
        "세 동의 공통 특성 문단이에요.\n\n"
        "청운동 종합 문단이에요.\n"
        "신교동 종합 문단이에요.\n"
        "사직동 종합 문단이에요."
    )


def test_comprehensive_summary_omits_missing_common_line() -> None:
    result = AnalysisSummarySnapshotService._format_comprehensive_summary(
        "핵심 비교 문단이에요.",
        None,
        ["청운동 종합 문단이에요.", "신교동 종합 문단이에요."],
    )

    assert result == (
        "핵심 비교 문단이에요.\n\n"
        "청운동 종합 문단이에요.\n"
        "신교동 종합 문단이에요."
    )


def test_comprehensive_summary_omits_empty_region_paragraph_section() -> None:
    result = AnalysisSummarySnapshotService._format_comprehensive_summary(
        "핵심 비교 문단이에요.",
        "두 동의 공통 특성 문단이에요.",
        [],
    )

    assert result == (
        "핵심 비교 문단이에요.\n"
        "두 동의 공통 특성 문단이에요."
    )


def test_core_comparison_combines_same_focus_region() -> None:
    result = AnalysisSummarySnapshotService._compose_core_summary(
        [
            (
                "사직동은 나머지 동에 비해 출퇴근 시간대 버스 이용이 "
                "상대적으로 활발한 편이에요."
            ),
            "생활 편의시설 접근성도 다른 두 동보다 좋아요.",
        ],
        [
            {
                "focus_subject": "사직동",
                "comparison_group": ["청운동", "신교동"],
            },
            {
                "focus_subject": "사직동",
                "comparison_group": ["청운동", "신교동"],
            },
        ],
    )

    assert result == (
        "사직동은 청운동과 신교동에 비해 출퇴근 시간대 버스 이용이 "
        "활발한 편이고 생활 편의시설 접근성도 좋은 편이에요."
    )


def test_pair_common_summary_is_used_when_three_way_common_is_missing() -> None:
    region_names = ["청운동", "신교동", "사직동"]
    regions = []
    for index, region_name in enumerate(region_names):
        summaries = _summaries()
        for category_key, item in summaries.items():
            item["summary"] = f"{region_name} {category_key} 문장이에요."
        if index < 2:
            summaries["traffic"]["summary"] = (
                "출퇴근 시간대 버스 이용객은 보통 수준이지만 "
                "지하철 이용이 다소 제한적인 지역이에요."
            )
        regions.append(
            {
                "region_code": str(index),
                "region_name": region_name,
                "snapshot": SimpleNamespace(summaries_json=summaries),
            }
        )

    common, excluded = AnalysisSummarySnapshotService._build_common_summary(
        regions
    )

    assert common == (
        "청운동과 신교동은 출퇴근 시간대 버스 이용객이 보통 수준이지만 "
        "지하철 이용이 다소 제한적인 지역이에요."
    )
    assert excluded["0"] == {"traffic"}
    assert excluded["1"] == {"traffic"}
    assert excluded["2"] == set()


def test_region_detail_summary_fixes_topic_particle_and_average_pair() -> None:
    result = AnalysisSummarySnapshotService._as_region_detail_summary(
        "생활 편의시설과 여가·교육시설은 모두 보통 수준이에요."
    )

    assert result == "생활 편의시설과 여가·교육시설이 모두 보통 수준이에요."


def test_region_detail_summary_does_not_change_predicate_particle() -> None:
    summary = (
        "대규모 공사의 영향을 덜 받고 "
        "소음과 관련된 불편이 적은 편이에요."
    )

    assert (
        AnalysisSummarySnapshotService._as_region_detail_summary(summary)
        == summary
    )
