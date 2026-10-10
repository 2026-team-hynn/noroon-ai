import hashlib
import json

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
        if not candidates:
            metric_sentence = self._metric_fallback_sentence(comparison_regions)
            if metric_sentence is None:
                raise ValueError("선택한 지역 사이에서 비교할 차이를 찾을 수 없습니다.")
            sentences = [metric_sentence[0]]
            mentioned_metrics = [metric_sentence[1]]
        else:
            sentences = []
            mentioned_metrics = []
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
                sentences.append(difference["sentence"])
                for item in comparison_regions:
                    for metric_key in item["snapshot"].summaries_json[
                        category_key
                    ]["mentioned_metrics"]:
                        if metric_key not in mentioned_metrics:
                            mentioned_metrics.append(metric_key)

        first_snapshot = comparison_regions[0]["snapshot"]
        return {
            "summary_type": "comparison",
            "region_codes": region_codes,
            "snapshot_version": first_snapshot.snapshot_version,
            "summary": " ".join(sentences),
            "mentioned_metrics": mentioned_metrics,
            "data_warning": any(
                item["snapshot"].data_warning for item in comparison_regions
            ),
        }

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
            "cctv_count": "CCTV가 잘 갖춰져 있습니다.",
            "flood_event_count": "침수 피해가 드문 편입니다.",
            "noise_construction_site_count": "대규모 공사의 영향을 덜 받습니다.",
            "noise_complaint_count": "소음 부담이 적습니다.",
            "restaurant_count": "식당 접근성이 좋습니다.",
            "convenience_facility_count": "생활 편의시설 접근성이 좋습니다.",
            "medical_facility_count": "의료시설 접근성이 좋습니다.",
            "education_leisure_facility_count": "여가·교육시설 접근성이 좋습니다.",
            "commute_bus_passenger_density": "출퇴근 시간대 버스 이용이 활발합니다.",
            "subway_accessibility_score": "지하철 접근성이 좋습니다.",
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
