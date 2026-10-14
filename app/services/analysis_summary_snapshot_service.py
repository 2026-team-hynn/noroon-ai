import hashlib
import json
import re

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.region import Region
from app.models.region_analysis_summary_snapshot import (
    RegionAnalysisSummarySnapshot,
)
from app.repositories.analysis_summary_snapshot_repository import (
    AnalysisSummarySnapshotRepository,
)
from app.services.gemini_summary_service import GeminiSummaryService


class AnalysisSummarySnapshotError(Exception):
    pass


class AnalysisSummarySnapshotBuilder:
    CATEGORY_KEYS = (
        "noise",
        "safety",
        "convenience",
        "traffic",
        "demographics",
    )

    def build(
        self,
        db: Session,
        region_code: str,
        snapshot_version: str,
        rag_version: str,
        prompt_version: str,
    ) -> dict:
        generator = GeminiSummaryService()
        payload = generator._build_payload(
            db=db,
            region_codes=[region_code],
        )
        generated = generator.build_category_summaries(
            db=db,
            region_code=region_code,
            categories=list(self.CATEGORY_KEYS),
        )
        region_payload = payload["regions"][0]
        categories = {
            item["category_key"]: item for item in region_payload["categories"]
        }

        summaries: dict[str, dict] = {}
        for category_key in self.CATEGORY_KEYS:
            generated_item = generated["summaries"][category_key]
            metric_states = self._metric_states(region_payload, category_key)
            category_state = categories.get(category_key)
            if category_state is None and category_key == "demographics":
                category_state = (
                    metric_states[0]
                    if metric_states
                    else {
                        "level": "average",
                        "comparison_percentile": 50.0,
                    }
                )
            if category_state is None:
                raise AnalysisSummarySnapshotError(
                    f"{region_code}의 {category_key} 비교 정보를 찾을 수 없습니다."
                )

            level = category_state["level"]
            summaries[category_key] = {
                "summary": generated_item["summary"],
                "level": level,
                "comparison_percentile": category_state["comparison_percentile"],
                "sentence_key": f"{category_key}_{level}",
                "metric_states": metric_states,
                "mentioned_metrics": generated_item["mentioned_metrics"],
                "data_warning": generated_item["data_warning"],
            }

        source = {
            "calculation_version": payload["calculation_version"],
            "region": region_payload,
            "rag_version": rag_version,
            "prompt_version": prompt_version,
        }
        content_hash = hashlib.sha256(
            json.dumps(source, ensure_ascii=False, sort_keys=True).encode("utf-8")
        ).hexdigest()
        return {
            "region_code": region_code,
            "snapshot_version": snapshot_version,
            "calculation_version": payload["calculation_version"],
            "feature_version": settings.FEATURE_VERSION,
            "rag_version": rag_version,
            "prompt_version": prompt_version,
            "model_name": settings.GEMINI_MODEL,
            "summaries_json": summaries,
            "content_hash": content_hash,
            "data_warning": any(
                item["data_warning"] for item in summaries.values()
            ),
            "status": "building",
        }

    @staticmethod
    def _metric_states(region_payload: dict, category_key: str) -> list[dict]:
        if category_key == "demographics":
            metrics = region_payload["demographics_metrics"]
        else:
            metrics = [
                metric
                for metric in region_payload["metrics"]
                if metric["category_key"] == category_key
            ]
        return [
            {
                "metric_key": metric["metric_key"],
                "level": metric["level"],
                "comparison_percentile": metric["comparison_percentile"],
                "phrase": metric["phrase"],
            }
            for metric in metrics
        ]


class AnalysisSummarySnapshotService:
    CATEGORY_KEYS = AnalysisSummarySnapshotBuilder.CATEGORY_KEYS
    COMPARISON_CATEGORY_KEYS = (
        "safety",
        "convenience",
        "noise",
        "traffic",
    )
    MAX_COMPARISON_CATEGORIES = 2
    COMMON_CATEGORY_ORDER = (
        "noise",
        "safety",
        "demographics",
        "convenience",
        "traffic",
    )
    REGION_DETAIL_TOPIC_SUBJECTS = (
        "생활 편의시설",
        "의료시설",
        "여가·교육시설",
        "식당",
        "출퇴근 시간대 버스 이용객",
        "지하철 접근성",
        "침수 피해",
        "CCTV 개수",
        "인구 구성",
    )

    def __init__(self) -> None:
        self.repository = AnalysisSummarySnapshotRepository()

    def get_region_summaries(
        self,
        db: Session,
        region_code: str,
        categories: list[str] | None = None,
    ) -> dict:
        selected_categories = categories or list(self.CATEGORY_KEYS)
        self._validate_categories(selected_categories)
        snapshots = self.repository.get_active_snapshots(db, [region_code])
        if len(snapshots) != 1:
            raise AnalysisSummarySnapshotError(
                "활성화된 지역 분석 요약 snapshot이 없습니다."
            )
        snapshot = snapshots[0]
        region = db.query(Region).filter(Region.region_code == region_code).first()
        if region is None:
            raise ValueError("존재하지 않는 지역 코드입니다.")

        summaries = {
            category_key: self._public_summary(
                snapshot.summaries_json[category_key]
            )
            for category_key in selected_categories
        }
        return {
            "region_code": region.region_code,
            "region_name": region.region_name,
            "snapshot_version": snapshot.snapshot_version,
            "data_version": snapshot.calculation_version,
            "summaries": summaries,
            "data_warning": any(
                item["data_warning"] for item in summaries.values()
            ),
        }

    def build_comparison(
        self,
        db: Session,
        region_codes: list[str],
    ) -> dict:
        if len(region_codes) not in {2, 3}:
            raise ValueError("비교 지역은 2개 또는 3개를 선택해야 합니다.")
        if len(set(region_codes)) != len(region_codes):
            raise ValueError("같은 지역을 중복 선택할 수 없습니다.")

        snapshots = self.repository.get_active_snapshots(db, region_codes)
        snapshot_by_code = {item.region_code: item for item in snapshots}
        missing_codes = [code for code in region_codes if code not in snapshot_by_code]
        if missing_codes:
            raise AnalysisSummarySnapshotError(
                "일부 지역의 활성 분석 요약 snapshot이 없습니다: "
                + ", ".join(missing_codes)
            )
        regions = db.query(Region).filter(Region.region_code.in_(region_codes)).all()
        region_by_code = {region.region_code: region for region in regions}
        if len(region_by_code) != len(region_codes):
            raise ValueError("존재하지 않는 지역 코드가 포함되어 있습니다.")

        comparison_regions = [
            {
                "region_code": code,
                "region_name": region_by_code[code].region_name,
                "snapshot": snapshot_by_code[code],
            }
            for code in region_codes
        ]
        candidates = self._comparison_candidates(comparison_regions)
        omit_region_paragraphs = False
        if not candidates:
            metric_sentence = self._metric_fallback_sentence(comparison_regions)
            if metric_sentence is None:
                sentences = [self._no_difference_sentence(comparison_regions)]
                mentioned_metrics = []
                omit_region_paragraphs = True
            else:
                sentences = [metric_sentence[0]]
                mentioned_metrics = [metric_sentence[1]]
            differences = []
        else:
            sentences = []
            differences = []
            mentioned_metrics = []
            previous_focus_subject = None
            for _, category_key in candidates[: self.MAX_COMPARISON_CATEGORIES]:
                category_regions = [
                    {
                        "region_name": item["region_name"],
                        "categories": [
                            {
                                "category_key": category_key,
                                "level": item["snapshot"].summaries_json[
                                    category_key
                                ]["level"],
                                "comparison_percentile": item[
                                    "snapshot"
                                ].summaries_json[category_key][
                                    "comparison_percentile"
                                ],
                            }
                        ],
                    }
                    for item in comparison_regions
                ]
                difference = GeminiSummaryService._required_difference(
                    category_regions
                )
                difference["comparison_group"] = [
                    item["region_name"]
                    for item in comparison_regions
                    if item["region_name"] not in difference["focus_subject"]
                ]
                sentence = self._select_comparison_sentence(
                    difference,
                    previous_focus_subject,
                )
                sentences.append(sentence)
                differences.append(difference)
                previous_focus_subject = difference["focus_subject"]
                for item in comparison_regions:
                    for metric_key in item["snapshot"].summaries_json[
                        category_key
                    ]["mentioned_metrics"]:
                        if metric_key not in mentioned_metrics:
                            mentioned_metrics.append(metric_key)

        core_summary = self._compose_core_summary(sentences, differences)
        common_summary, common_categories = self._build_common_summary(
            comparison_regions
        )
        region_paragraphs = (
            []
            if omit_region_paragraphs
            else [
                self._build_region_paragraph(
                    region,
                    common_categories.get(region["region_code"], set()),
                )
                for region in comparison_regions
            ]
        )
        summary = self._format_comprehensive_summary(
            core_summary,
            common_summary,
            region_paragraphs,
        )
        mentioned_metrics = self._all_mentioned_metrics(comparison_regions)

        first_snapshot = comparison_regions[0]["snapshot"]
        return {
            "summary_type": "comparison",
            "region_codes": region_codes,
            "snapshot_version": first_snapshot.snapshot_version,
            "summary": summary,
            "mentioned_metrics": mentioned_metrics,
            "data_warning": any(
                item["snapshot"].data_warning for item in comparison_regions
            ),
        }

    @classmethod
    def _compose_core_summary(
        cls,
        sentences: list[str],
        differences: list[dict],
    ) -> str:
        if (
            len(sentences) != 2
            or len(differences) != 2
            or differences[0]["focus_subject"]
            != differences[1]["focus_subject"]
        ):
            return " ".join(sentences)

        first = sentences[0]
        comparison_group = differences[0].get("comparison_group", [])
        if len(comparison_group) == 2:
            named_group = cls._join_region_names(comparison_group)
            first = first.replace("나머지 동에 비해", f"{named_group}에 비해")
            first = first.replace("다른 두 동에 비해", f"{named_group}에 비해")
            first = first.replace("상대적으로 ", "")
        first = cls._as_comparison_clause(first)

        second = sentences[1]
        for relation in (
            "다른 두 동보다 ",
            "나머지 동보다 ",
            *(f"{name}보다 " for name in differences[1].get("comparison_group", [])),
        ):
            second = second.replace(relation, "")
        if second.endswith("좋아요."):
            second = second[: -len("좋아요.")] + "좋은 편이에요."
        elif second.endswith("양호해요."):
            second = second[: -len("양호해요.")] + "양호한 편이에요."
        return f"{first} {second}"

    @staticmethod
    def _as_comparison_clause(sentence: str) -> str:
        replacements = (
            ("한 편이에요.", "한 편이고"),
            ("적은 편이에요.", "적은 편이고"),
            ("좋아요.", "좋고"),
            ("필요해요.", "필요하고"),
            ("부족해요.", "부족하고"),
            ("양호해요.", "양호하고"),
        )
        for ending, replacement in replacements:
            if sentence.endswith(ending):
                return sentence[: -len(ending)] + replacement
        return sentence.rstrip(".") + "이고"

    @classmethod
    def _build_common_summary(
        cls,
        regions: list[dict],
    ) -> tuple[str | None, dict[str, set[str]]]:
        common_categories = {
            region["region_code"]: set() for region in regions
        }
        all_shared = [
            category_key
            for category_key in cls.COMMON_CATEGORY_ORDER
            if len(
                {
                    region["snapshot"].summaries_json[category_key]["summary"]
                    for region in regions
                }
            )
            == 1
        ]
        if all_shared:
            subject = "두 동 모두" if len(regions) == 2 else "세 동 모두"
            for categories in common_categories.values():
                categories.update(all_shared)
            return (
                cls._compose_common_paragraph(subject, regions[0], all_shared),
                common_categories,
            )

        if len(regions) != 3:
            return None, common_categories

        pair_candidates = []
        for first_index, second_index in ((0, 1), (0, 2), (1, 2)):
            shared = [
                category_key
                for category_key in cls.COMMON_CATEGORY_ORDER
                if regions[first_index]["snapshot"].summaries_json[category_key][
                    "summary"
                ]
                == regions[second_index]["snapshot"].summaries_json[category_key][
                    "summary"
                ]
            ]
            if shared:
                pair_candidates.append((len(shared), first_index, second_index, shared))
        if not pair_candidates:
            return None, common_categories

        _, first_index, second_index, shared = max(
            pair_candidates,
            key=lambda item: item[0],
        )
        pair = [regions[first_index], regions[second_index]]
        subject = cls._topic_subject(
            cls._join_region_names([item["region_name"] for item in pair])
        )
        for item in pair:
            common_categories[item["region_code"]].update(shared)
        return (
            cls._compose_common_paragraph(subject, pair[0], shared),
            common_categories,
        )

    @classmethod
    def _compose_common_paragraph(
        cls,
        subject: str,
        reference_region: dict,
        category_keys: list[str],
    ) -> str:
        phrases = [
            cls._commonize_summary(
                category_key,
                reference_region["snapshot"].summaries_json[category_key]["summary"],
            )
            for category_key in category_keys
        ]
        first_phrase = cls._as_region_detail_summary(phrases[0])
        return f"{subject} {first_phrase}" + (
            " " + " ".join(phrases[1:]) if len(phrases) > 1 else ""
        )

    @staticmethod
    def _commonize_summary(category_key: str, summary: str) -> str:
        if category_key == "noise":
            return summary.replace(
                "대규모 공사의 영향을 덜 받는 지역이고 ",
                "대규모 공사의 영향을 덜 받고 ",
            ).replace(
                "대규모 공사의 영향을 받기 쉬운 지역이고 ",
                "대규모 공사의 영향을 받기 쉽고 ",
            )
        if category_key == "safety":
            return summary.replace(
                "침수 피해가 드문 편이고 CCTV가 다소 부족한 편이에요.",
                "침수 피해가 드문 편이지만 CCTV는 다소 부족해요.",
            )
        if category_key == "demographics":
            if summary == "특정 연령대가 두드러지지 않고 조화로워요.":
                return "인구 구성은 특정 연령대가 두드러지지 않고 조화로워요."
            age_summary, separator, foreign_summary = summary.partition(". ")
            age_summary = (
                age_summary.removesuffix(".").removesuffix("편이에요").rstrip()
            )
            age_summary = age_summary.replace(
                " 많이 거주하는 편이고 ",
                " 많이 거주하고 ",
            )
            common = f"인구 구성은 {age_summary} 모습이 공통적이에요."
            if separator:
                return f"{common} {foreign_summary}"
            return common
        return summary

    @classmethod
    def _build_region_paragraph(
        cls,
        region: dict,
        excluded_categories: set[str],
    ) -> str:
        categories = [
            category_key
            for category_key in cls.CATEGORY_KEYS
            if category_key not in excluded_categories
        ]
        if not categories:
            return f"{region['region_name']}은 앞서 설명한 공통 특성을 보여요."
        summaries = [
            region["snapshot"].summaries_json[category_key]["summary"]
            for category_key in categories
        ]
        first_summary = cls._as_region_detail_summary(summaries[0])
        return f"{cls._topic_subject(region['region_name'])} {first_summary}" + (
            " " + " ".join(summaries[1:]) if len(summaries) > 1 else ""
        )

    @classmethod
    def _as_region_detail_summary(cls, summary: str) -> str:
        combined_average = re.fullmatch(
            r"(?P<first>.+?)(?P<conjunction>과|와) "
            r"(?P<second>.+?)(?:은|는) 모두 보통 수준이에요\.",
            summary,
        )
        if combined_average is not None:
            first = combined_average.group("first")
            conjunction = combined_average.group("conjunction")
            second = combined_average.group("second")
            particle = cls._subject_particle(second)
            return (
                f"{first}{conjunction} {second}{particle} "
                "모두 보통 수준이에요."
            )

        average_pair = re.fullmatch(
            r"(?P<first>.+?)(?:은|는) 보통 수준(?:이며|이고), "
            r"(?P<second>.+?)(?:은|는) 보통 수준이에요\.",
            summary,
        )
        if average_pair is not None:
            first = average_pair.group("first")
            second = average_pair.group("second")
            conjunction = GeminiSummaryService._subject_conjunction(first)
            particle = cls._subject_particle(second)
            return f"{first}{conjunction} {second}{particle} 보통 수준이에요."

        subjects = "|".join(
            re.escape(subject) for subject in cls.REGION_DETAIL_TOPIC_SUBJECTS
        )
        topic = re.match(
            rf"^(?P<subject>{subjects})(?:은|는) ",
            summary,
        )
        if topic is None:
            return summary
        subject = topic.group("subject")
        return (
            f"{subject}{cls._subject_particle(subject)} "
            + summary[topic.end() :]
        )

    @staticmethod
    def _format_comprehensive_summary(
        core_summary: str,
        common_summary: str | None,
        region_paragraphs: list[str],
    ) -> str:
        header = core_summary
        if common_summary is not None:
            header += f"\n{common_summary}"
        if not region_paragraphs:
            return header
        return f"{header}\n\n" + "\n".join(region_paragraphs)

    @classmethod
    def _all_mentioned_metrics(cls, regions: list[dict]) -> list[str]:
        mentioned_metrics = []
        for region in regions:
            for category_key in cls.CATEGORY_KEYS:
                for metric_key in region["snapshot"].summaries_json[category_key][
                    "mentioned_metrics"
                ]:
                    if metric_key not in mentioned_metrics:
                        mentioned_metrics.append(metric_key)
        return mentioned_metrics

    @staticmethod
    def _join_region_names(region_names: list[str]) -> str:
        if len(region_names) == 1:
            return region_names[0]
        if len(region_names) == 2:
            conjunction = GeminiSummaryService._subject_conjunction(region_names[0])
            return f"{region_names[0]}{conjunction} {region_names[1]}"
        return ", ".join(region_names[:-1]) + f", {region_names[-1]}"

    @classmethod
    def _no_difference_sentence(cls, regions: list[dict]) -> str:
        region_names = [region["region_name"] for region in regions]
        joined_names = cls._join_region_names(region_names)
        return (
            f"{cls._topic_subject(joined_names)} "
            "주요 생활 특성이 전반적으로 비슷해요."
        )

    @staticmethod
    def _topic_subject(subject: str) -> str:
        last_character = subject.rstrip()[-1]
        if "가" <= last_character <= "힣":
            has_final_consonant = (ord(last_character) - ord("가")) % 28 != 0
            return subject + ("은" if has_final_consonant else "는")
        return subject + "은"

    @staticmethod
    def _subject_particle(subject: str) -> str:
        last_character = subject.rstrip()[-1]
        if "가" <= last_character <= "힣":
            has_final_consonant = (ord(last_character) - ord("가")) % 28 != 0
            return "이" if has_final_consonant else "가"
        return "이"

    def _comparison_candidates(self, regions: list[dict]) -> list[tuple[float, str]]:
        candidates = []
        for category_key in self.COMPARISON_CATEGORY_KEYS:
            values = [
                item["snapshot"].summaries_json[category_key][
                    "comparison_percentile"
                ]
                for item in regions
            ]
            spread = max(values) - min(values)
            if spread > 0:
                candidates.append((spread, category_key))
        return sorted(candidates, key=lambda item: item[0], reverse=True)

    @staticmethod
    def _select_comparison_sentence(
        difference: dict,
        previous_focus_subject: str | None,
    ) -> str:
        if (
            previous_focus_subject is not None
            and difference["focus_subject"] == previous_focus_subject
        ):
            return difference["additive_sentence"]
        return difference["sentence"]

    @classmethod
    def _metric_fallback_sentence(
        cls,
        regions: list[dict],
    ) -> tuple[str, str] | None:
        metrics_by_region = []
        for region in regions:
            metrics = {
                metric["metric_key"]: metric
                for category_key in cls.COMPARISON_CATEGORY_KEYS
                for metric in region["snapshot"].summaries_json[category_key][
                    "metric_states"
                ]
            }
            metrics_by_region.append(metrics)
        common_keys = set.intersection(
            *(set(metrics) for metrics in metrics_by_region)
        )
        candidates = []
        for metric_key in common_keys:
            values = [
                metrics[metric_key]["comparison_percentile"]
                for metrics in metrics_by_region
            ]
            spread = max(values) - min(values)
            if spread > 0:
                candidates.append((spread, metric_key, values))
        if not candidates:
            return None

        _, metric_key, values = max(candidates, key=lambda item: item[0])
        best_index = values.index(min(values))
        worst_index = values.index(max(values))
        best_name = regions[best_index]["region_name"]
        worst_name = regions[worst_index]["region_name"]
        phrase = {
            "cctv_count": "CCTV가 잘 갖춰져 있어요.",
            "flood_event_count": "침수 피해가 드문 편이에요.",
            "noise_construction_site_count": "대규모 공사의 영향을 덜 받아요.",
            "noise_complaint_count": "소음 부담이 적어요.",
            "restaurant_count": "식당 접근성이 좋아요.",
            "convenience_facility_count": "생활 편의시설 접근성이 좋아요.",
            "medical_facility_count": "의료시설 접근성이 좋아요.",
            "education_leisure_facility_count": "여가·교육시설 접근성이 좋아요.",
            "commute_bus_passenger_density": "출퇴근 시간대 버스 이용이 활발해요.",
            "subway_accessibility_score": "지하철 접근성이 좋아요.",
        }.get(metric_key)
        if phrase is None:
            return None
        return f"{best_name}은 {worst_name}에 비해 {phrase}", metric_key

    @classmethod
    def validate_snapshot(cls, snapshot: RegionAnalysisSummarySnapshot) -> list[str]:
        errors = []
        summaries = snapshot.summaries_json or {}
        if set(summaries) != set(cls.CATEGORY_KEYS):
            errors.append("카테고리 구성이 올바르지 않습니다.")
        for category_key in cls.CATEGORY_KEYS:
            item = summaries.get(category_key)
            if not isinstance(item, dict):
                continue
            if not item.get("summary"):
                errors.append(f"{category_key} summary가 없습니다.")
            if item.get("level") not in {
                "very_high",
                "high",
                "average",
                "low",
                "very_low",
            }:
                errors.append(f"{category_key} level이 올바르지 않습니다.")
            percentile = item.get("comparison_percentile")
            if percentile is None or not 0 <= percentile <= 100:
                errors.append(
                    f"{category_key} comparison_percentile이 올바르지 않습니다."
                )
            errors.extend(
                f"{category_key}: {violation}"
                for violation in GeminiSummaryService._summary_violations(
                    item.get("summary", "")
                )
            )
        return errors

    @classmethod
    def _validate_categories(cls, categories: list[str]) -> None:
        if not categories:
            raise ValueError("카테고리를 최소 1개 선택해야 합니다.")
        if len(set(categories)) != len(categories):
            raise ValueError("같은 카테고리를 중복 선택할 수 없습니다.")
        if set(categories) - set(cls.CATEGORY_KEYS):
            raise ValueError("지원하지 않는 카테고리입니다.")

    @staticmethod
    def _public_summary(item: dict) -> dict:
        return {
            "summary": item["summary"],
            "mentioned_metrics": item["mentioned_metrics"],
            "data_warning": item["data_warning"],
        }
