from app.services.analysis_summary_service import (
    AnalysisSummaryService,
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


def test_summary_categories_exclude_housing() -> None:
    assert "housing" not in AnalysisSummaryService.CATEGORY_KEYS
    assert "housing" not in GeminiSummaryService.DEFAULT_CATEGORY_KEYS


def test_comparison_selects_largest_two_category_differences() -> None:
    service = AnalysisSummaryService()
    regions = [
        {
            "analysis": {"summaries_json": _summaries(offset)},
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


def test_metric_fallback_uses_composed_metric_states() -> None:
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
            "analysis": {"summaries_json": first},
        },
        {
            "region_name": "신교동",
            "analysis": {"summaries_json": second},
        },
    ]

    result = AnalysisSummaryService._metric_fallback_sentence(regions)

    assert result == (
        "청운동은 신교동에 비해 지하철 접근성이 좋아요.",
        "subway_accessibility_score",
    )


def test_metric_fallback_describes_lower_bus_activity() -> None:
    first = _summaries()
    second = _summaries()
    for category in first.values():
        category["comparison_percentile"] = 50
    for category in second.values():
        category["comparison_percentile"] = 50
    first["traffic"]["metric_states"][0].update(
        metric_key="commute_bus_passenger_density",
        comparison_percentile=10,
    )
    second["traffic"]["metric_states"][0].update(
        metric_key="commute_bus_passenger_density",
        comparison_percentile=90,
    )
    regions = [
        {
            "region_name": "청운동",
            "analysis": {"summaries_json": first},
        },
        {
            "region_name": "신교동",
            "analysis": {"summaries_json": second},
        },
    ]

    assert AnalysisSummaryService._metric_fallback_sentence(regions) == (
        "청운동은 신교동에 비해 출퇴근 시간대 버스 이용객이 더 적어요.",
        "commute_bus_passenger_density",
    )


def test_no_difference_sentence_returns_comparison_instead_of_error() -> None:
    regions = [
        {"region_name": "오곡동"},
        {"region_name": "오쇠동"},
    ]

    result = AnalysisSummaryService._no_difference_sentence(regions)

    assert result == "오곡동과 오쇠동은 주요 생활 특성이 전반적으로 비슷해요."


def test_comparison_with_identical_analyses_returns_fallback_summary() -> None:
    analyses = [
        {
            "region_code": region_code,
            "region_name": region_name,
            "summaries_json": _summaries(),
            "data_warning": False,
        }
        for region_code, region_name in (
            ("1150011200", "오곡동"),
            ("1150011300", "오쇠동"),
        )
    ]

    service = AnalysisSummaryService()
    service.composer = type(
        "FakeComposer",
        (),
        {
            "build": lambda self, db, codes: {
                "calculation_version": "2026.10-percentile-v3",
                "analyses": analyses,
            }
        },
    )()

    result = service.build_comparison(
        object(),
        ["1150011200", "1150011300"],
    )

    assert result["summary_type"] == "comparison"
    assert result["summary"].startswith(
        "오곡동과 오쇠동은 주요 생활 특성이 전반적으로 비슷해요."
    )
    assert "앞서 설명한 공통 특성" not in result["summary"]
    assert not result["summary"].endswith("\n")


def test_comparison_with_category_difference_keeps_region_paragraphs() -> None:
    analyses = [
        {
            "region_code": "1111010100",
            "region_name": "청운동",
            "summaries_json": _summaries(0),
            "data_warning": False,
        },
        {
            "region_code": "1111010200",
            "region_name": "신교동",
            "summaries_json": _summaries(10),
            "data_warning": False,
        },
    ]
    service = AnalysisSummaryService()
    service.composer = type(
        "FakeComposer",
        (),
        {
            "build": lambda self, db, codes: {
                "calculation_version": "2026.10-percentile-v3",
                "analyses": analyses,
            }
        },
    )()

    result = service.build_comparison(
        object(),
        ["1111010100", "1111010200"],
    )

    assert "청운동은 앞서 설명한 공통 특성을 보여요." in result["summary"]
    assert "신교동은 앞서 설명한 공통 특성을 보여요." in result["summary"]


def test_traffic_comparison_uses_congestion_phrases_without_mislabeling_score() -> None:
    first = _summaries()
    second = _summaries()
    for summaries in (first, second):
        for category_key, category in summaries.items():
            if category_key != "traffic":
                category["comparison_percentile"] = 50
    first["traffic"].update(
        comparison_percentile=10,
        summary=(
            "지하철 접근성이 좋은 편이고 "
            "출퇴근 시간대 버스 이용객 수가 적고 한적해요."
        ),
    )
    second["traffic"].update(
        comparison_percentile=90,
        summary=(
            "지하철 이용이 다소 제한적이고 "
            "출퇴근 시간대 버스 이용객이 많아 매우 혼잡해요."
        ),
    )
    analyses = [
        {
            "region_code": code,
            "region_name": name,
            "summaries_json": summaries,
            "data_warning": False,
        }
        for code, name, summaries in (
            ("1111010100", "청운동", first),
            ("1111010200", "신교동", second),
        )
    ]
    service = AnalysisSummaryService()
    service.composer = type(
        "FakeComposer",
        (),
        {
            "build": lambda self, db, codes: {
                "calculation_version": "2026.10-percentile-v8",
                "analyses": analyses,
            }
        },
    )()

    result = service.build_comparison(
        object(), ["1111010100", "1111010200"]
    )

    assert "청운동은 신교동에 비해 교통 여건이 상대적으로 좋은 편이에요." in result[
        "summary"
    ]
    assert "지하철 접근성이 좋은 편이고 출퇴근 시간대 버스 이용객 수가 적고 한적해요." in result[
        "summary"
    ]
    assert "지하철 이용이 다소 제한적이고 출퇴근 시간대 버스 이용객이 많아 매우 혼잡해요." in result[
        "summary"
    ]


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

    assert AnalysisSummaryService._select_comparison_sentence(
        difference,
        previous_focus_subject="사직동",
    ) == "생활 편의시설 접근성도 다른 두 동보다 좋아요."


def test_comprehensive_summary_uses_requested_line_breaks() -> None:
    result = AnalysisSummaryService._format_comprehensive_summary(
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
    result = AnalysisSummaryService._format_comprehensive_summary(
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
    result = AnalysisSummaryService._format_comprehensive_summary(
        "핵심 비교 문단이에요.",
        "두 동의 공통 특성 문단이에요.",
        [],
    )

    assert result == (
        "핵심 비교 문단이에요.\n"
        "두 동의 공통 특성 문단이에요."
    )


def test_core_comparison_combines_same_focus_region() -> None:
    result = AnalysisSummaryService._compose_core_summary(
        [
            (
                "사직동은 나머지 동에 비해 출퇴근 시간대 버스 이용객이 "
                "비교적 적은 편이에요."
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
        "사직동은 청운동과 신교동에 비해 출퇴근 시간대 버스 이용객이 "
        "비교적 적은 편이고 생활 편의시설 접근성도 좋은 편이에요."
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
                "지하철 이용이 다소 제한적이지만 "
                "출퇴근 시간대 버스 이용객 수는 보통 수준이라 혼잡하지는 않아요."
            )
        regions.append(
            {
                "region_code": str(index),
                "region_name": region_name,
                "analysis": {"summaries_json": summaries},
            }
        )

    common, excluded = AnalysisSummaryService._build_common_summary(
        regions
    )

    assert common == (
        "청운동과 신교동은 지하철 이용이 다소 제한적이지만 "
        "출퇴근 시간대 버스 이용객 수는 보통 수준이라 혼잡하지는 않아요."
    )
    assert excluded["0"] == {"traffic"}
    assert excluded["1"] == {"traffic"}
    assert excluded["2"] == set()


def test_region_detail_summary_fixes_topic_particle_and_average_pair() -> None:
    result = AnalysisSummaryService._as_region_detail_summary(
        "생활 편의시설과 여가·교육시설은 모두 보통 수준이에요."
    )

    assert result == "생활 편의시설과 여가·교육시설이 모두 보통 수준이에요."


def test_region_detail_summary_does_not_change_predicate_particle() -> None:
    summary = (
        "대규모 공사의 영향을 덜 받고 "
        "소음과 관련된 불편이 적은 편이에요."
    )

    assert (
        AnalysisSummaryService._as_region_detail_summary(summary)
        == summary
    )
