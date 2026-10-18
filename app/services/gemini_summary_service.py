import json
import re
import time
from decimal import Decimal

from google import genai
from google.genai import types
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.constants.metric_definition import METRIC_DEFINITIONS
from app.feature.traffic_score import TrafficScoreCalculator
from app.models.region import Region
from app.models.region_category_percentile_snapshot import (
    RegionCategoryPercentileSnapshot,
)
from app.models.region_metric_percentile_snapshot import RegionMetricPercentileSnapshot
from app.services.population_value_formatter import round_population_ratio


class GeminiSummaryError(Exception):
    pass


class GeminiSummaryOutput(BaseModel):
    summary: str
    mentioned_metrics: list[str]
    data_warning: bool


class GeminiCategorySummaryItem(BaseModel):
    category_key: str
    summary: str
    mentioned_metrics: list[str]
    data_warning: bool


class GeminiCategorySummaryOutput(BaseModel):
    summaries: list[GeminiCategorySummaryItem]


class GeminiSummaryService:
    MAX_RETRY_COUNT = 3
    MAX_SUMMARY_METRICS = 2
    # The bus score subtracts at most 10 points; these limits use actual points.
    BUS_LOW_PENALTY_LIMIT = Decimal("3")
    BUS_HIGH_PENALTY_LIMIT = Decimal("7")
    AGE_METRIC_KEYS = {
        "population_age_under_20_ratio",
        "population_age_20_39_ratio",
        "population_age_40_59_ratio",
        "population_age_60_79_ratio",
        "population_age_80_plus_ratio",
    }
    BALANCED_DEMOGRAPHICS_SUMMARY = (
        "특정 연령대가 두드러지지 않고 조화로워요."
    )
    FORBIDDEN_SUMMARY_TERMS = (
        "지표",
        "데이터",
        "수치",
        "건수",
        "비율",
        "백분위",
        "순위",
        "점수",
        "혼잡도",
        "밀집도",
        "CCTV 수",
        "공사장 수",
        "설치",
        "이며",
    )
    DEFAULT_CATEGORY_KEYS = (
        "noise",
        "safety",
        "convenience",
        "traffic",
        "demographics",
    )
    METRIC_DIRECTIONS = {
        definition.metric_key: definition.direction
        for definition in METRIC_DEFINITIONS
    }
    CATEGORY_METRIC_MARKERS = {
        "noise_complaint_count": ("소음",),
        "noise_construction_site_count": ("공사",),
        "cctv_count": ("CCTV",),
        "flood_event_count": ("침수",),
        "restaurant_count": ("식당",),
        "convenience_facility_count": ("생활 편의시설",),
        "medical_facility_count": ("의료시설",),
        "education_leisure_facility_count": ("여가", "교육"),
        "commute_bus_passenger_density": ("버스",),
        "subway_accessibility_score": ("지하철",),
        "population_age_under_20_ratio": ("20세 미만",),
        "population_age_20_39_ratio": ("20·30대",),
        "population_age_40_59_ratio": ("40·50대",),
        "population_age_60_79_ratio": ("60·70대",),
        "population_age_80_plus_ratio": ("80대 이상",),
        "population_domestic_ratio": ("내국인",),
        "population_foreign_ratio": ("외국인",),
    }
    AVERAGE_METRIC_SUBJECTS = {
        "cctv_count": "CCTV 개수",
        "flood_event_count": "침수 피해",
        "restaurant_count": "식당",
        "convenience_facility_count": "생활 편의시설",
        "medical_facility_count": "의료시설",
        "education_leisure_facility_count": "여가·교육시설",
        "commute_bus_passenger_density": "출퇴근 시간대 버스 이용객",
        "subway_accessibility_score": "지하철 접근성",
    }
    GRAMMAR_REPLACEMENTS = (
        ("이에요만, ", "이지만 "),
        ("이에요만 ", "이지만 "),
        ("예요만, ", "이지만 "),
        ("예요만 ", "이지만 "),
        ("이에요고 ", "이고 "),
        ("예요고 ", "이고 "),
        ("이에요와 ", "이고 "),
        ("예요와 ", "이고 "),
        ("이에요, ", "이고 "),
        ("예요, ", "이고 "),
        ("입니다만, ", "이지만 "),
        ("입니다만 ", "이지만 "),
        ("입니다, 그리고 ", "이고 "),
        ("입니다,그리고 ", "이고 "),
        ("입니다 및 ", "이고 "),
        ("입니다 이며 ", "이고 "),
        ("입니다이며 ", "이고 "),
        ("입니다과 ", "이고 "),
        ("입니다고 ", "이고 "),
        ("입니다와 ", "이고 "),
        ("입니다, ", "이고 "),
        ("입니다 ", "이고 "),
    )

    @staticmethod
    def _generate_structured(prompt: str, response_model: type[BaseModel]) -> BaseModel:
        client = genai.Client(
            api_key=settings.GEMINI_API_KEY,
            http_options=types.HttpOptions(
                timeout=settings.GEMINI_TIMEOUT_SECONDS * 1000,
                retry_options=types.HttpRetryOptions(
                    attempts=1,
                ),
            ),
        )
        interaction = client.interactions.create(
            model=settings.GEMINI_MODEL,
            input=prompt,
            tools=[
                {
                    "type": "file_search",
                    "file_search_store_names": [
                        settings.GEMINI_FILE_SEARCH_STORE_NAME,
                    ],
                }
            ],
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": response_model.model_json_schema(),
            },
            timeout=settings.GEMINI_TIMEOUT_SECONDS,
        )
        return response_model.model_validate_json(interaction.output_text)

    def build(
        self,
        db: Session,
        region_codes: list[str],
        contract_type: str | None = None,
    ) -> GeminiSummaryOutput:
        if len(region_codes) not in {1, 2, 3}:
            raise ValueError("지역은 1개에서 3개까지 선택할 수 있습니다.")
        if len(set(region_codes)) != len(region_codes):
            raise ValueError("같은 지역을 중복 선택할 수 없습니다.")
        if not settings.GEMINI_API_KEY or not settings.GEMINI_FILE_SEARCH_STORE_NAME:
            raise GeminiSummaryError("Gemini RAG 설정이 완료되지 않았습니다.")

        payload = self._build_payload(
            db=db,
            region_codes=region_codes,
            contract_type=contract_type,
        )
        # Gemini calls can take minutes; do not hold a pooled DB connection while waiting.
        db.rollback()
        task_type = "single_summary" if len(region_codes) == 1 else "comparison_summary"
        if task_type == "comparison_summary":
            payload = self._build_comparison_payload(payload)
        prompt = (
            "File Search의 Noroon 규칙 중 task_type에 해당하는 규칙을 따른다. "
            "입력의 정성 상태를 자연스러운 생활 언어로 풀어 쓴다. "
            "입력에 없는 사실을 만들지 않는다. "
            "summary에 지표, 데이터, 수치, 건수, 비율, 순위, 점수, "
            "혼잡도, 밀집도, CCTV 수, 공사장 수, 설치를 쓰지 않는다. "
            "average는 입력 phrase의 카테고리별 생활 표현을 그대로 사용한다. "
            "모든 사용자 설명은 자연스러운 해요체로 작성한다. "
            "'입니다', '습니다' 같은 합쇼체는 사용하지 않는다. "
            "입력의 phrase에 있는 생활 표현을 다른 기술 용어로 바꾸지 않는다. "
            "비교 요약은 required_difference에 지정된 문장만 순서대로 쓴다. "
            "앞뒤에 설명이나 공통점을 추가하지 않는다. "
            "세부 metric이나 시설을 나열하지 않는다. "
            "'다른 두 동'처럼 비교 대상이 명확한 표현을 사용할 수 있다. "
            "required_difference의 context_sentence가 있으면 먼저 그대로 쓰고, "
            "sentence와 common_sentences도 반드시 순서대로 그대로 포함한다. "
            "모든 지역의 공통점만 나열해서는 안 된다. "
            "응답은 지정된 JSON 스키마만 반환한다.\n"
            f"task_type={task_type}\n"
            f"input={json.dumps(payload, ensure_ascii=False)}"
        )
        for attempt in range(self.MAX_RETRY_COUNT):
            try:
                output = self._generate_structured(prompt, GeminiSummaryOutput)
                output.mentioned_metrics = self._normalize_mentioned_metrics(
                    output.mentioned_metrics
                )
                if task_type == "comparison_summary":
                    output.summary = self._required_comparison_summary(
                        payload["required_difference"]
                    )
                violations = self._summary_violations(
                    output.summary,
                    required_region_names=(
                        []
                    ),
                    required_difference_sentence=(
                        payload["required_difference"]["sentence"]
                        if task_type == "comparison_summary"
                        else None
                    ),
                    required_context_sentence=(
                        payload["required_difference"].get("context_sentence")
                        if task_type == "comparison_summary"
                        else None
                    ),
                    required_summary=(
                        self._required_comparison_summary(
                            payload["required_difference"]
                        )
                        if task_type == "comparison_summary"
                        else None
                    ),
                )
                if violations:
                    if attempt == self.MAX_RETRY_COUNT - 1:
                        raise GeminiSummaryError(
                            "Gemini 요약이 문장 규칙을 충족하지 못했습니다."
                        )
                    prompt += (
                        "\n이전 응답은 다음 이유로 사용할 수 없다: "
                        + ", ".join(violations)
                        + ". 모든 규칙을 지켜 다시 작성한다."
                    )
                    continue
                output.mentioned_metrics = self._comparison_mentioned_metrics(
                    summary=output.summary,
                    mentioned_metrics=output.mentioned_metrics,
                )
                return output
            except Exception as exc:
                is_rate_limited = "RESOURCE_EXHAUSTED" in str(exc)
                if not is_rate_limited or attempt == self.MAX_RETRY_COUNT - 1:
                    raise GeminiSummaryError(
                        "Gemini 요약 생성에 실패했습니다."
                    ) from exc
                time.sleep(2 ** (attempt + 1))

        raise GeminiSummaryError("Gemini 요약 생성에 실패했습니다.")

    def build_category_summaries(
        self,
        db: Session,
        region_code: str,
        categories: list[str] | None = None,
    ) -> dict:
        selected_categories = categories or list(self.DEFAULT_CATEGORY_KEYS)
        if not selected_categories:
            raise ValueError("카테고리를 최소 1개 선택해야 합니다.")
        if len(set(selected_categories)) != len(selected_categories):
            raise ValueError("같은 카테고리를 중복 선택할 수 없습니다.")
        invalid = set(selected_categories) - set(self.DEFAULT_CATEGORY_KEYS)
        if invalid:
            raise ValueError("지원하지 않는 카테고리입니다.")
        payload = self._build_payload(
            db=db,
            region_codes=[region_code],
        )
        # The payload is plain data; release the read transaction before external I/O.
        db.rollback()
        region_payload = payload["regions"][0]
        summaries_by_category: dict[str, GeminiCategorySummaryItem] = {}
        if "demographics" in selected_categories:
            demographics_metrics = region_payload["demographics_metrics"]
            summaries_by_category["demographics"] = GeminiCategorySummaryItem(
                category_key="demographics",
                summary=self.compose_demographics_summary(
                    [metric["phrase"] for metric in demographics_metrics]
                ),
                mentioned_metrics=[
                    metric["metric_key"] for metric in demographics_metrics
                ],
                data_warning=False,
            )
        gemini_categories = [
            category
            for category in selected_categories
            if category != "demographics"
        ]

        if gemini_categories:
            if (
                not settings.GEMINI_API_KEY
                or not settings.GEMINI_FILE_SEARCH_STORE_NAME
            ):
                raise GeminiSummaryError("Gemini RAG 설정이 완료되지 않았습니다.")
            category_input = []
            for category_key in gemini_categories:
                item = {"category_key": category_key}
                candidates = [
                    metric
                    for metric in region_payload["metrics"]
                    if metric["category_key"] == category_key
                ]
                item["metrics"] = [
                    {
                        key: metric[key]
                        for key in (
                            "category_key",
                            "metric_key",
                            "level",
                            "is_zero",
                            "phrase",
                        )
                    }
                    for metric in sorted(
                        candidates,
                        key=self._metric_salience,
                        reverse=True,
                    )[: self.MAX_SUMMARY_METRICS]
                ]
                category_input.append(item)

            prompt = (
                "File Search의 category_summary 규칙을 따른다. "
                "입력의 정성 상태를 자연스러운 생활 언어로 풀어 쓴다. "
                "입력에 없는 사실을 만들지 않는다. "
                "summary에 지표, 데이터, 수치, 건수, 비율, 순위, 점수, "
                "혼잡도, 밀집도, CCTV 수, 공사장 수, 설치를 쓰지 않는다. "
                "average는 입력 phrase의 카테고리별 생활 표현을 그대로 사용한다. "
                "모든 사용자 설명은 자연스러운 해요체로 작성한다. "
                "'입니다', '습니다' 같은 합쇼체는 사용하지 않는다. "
                "각 metric의 phrase를 그대로 활용해 자연스럽게 묶는다. "
                "카테고리마다 반드시 한 문장만 작성한다. "
                "각 phrase의 대상(CCTV, 침수 피해, 버스, 지하철, 시설, 연령대 등)을 "
                "생략하지 않고 모든 입력 phrase의 의미를 포함한다. "
                "중간 절은 '이고', '지만' 같은 연결어미로 이어 쓰고, "
                "'이에요', '예요', '해요' 같은 종결어미는 문장 마지막에만 쓴다. "
                "둘 이상의 대상에 같은 평가 표현을 쓸 때는 평가를 반복하지 말고 "
                "대상을 'A와/과 B'로 묶어 한 번만 서술한다. "
                "'이에요고', '예요와', '해요,' 같은 표현은 사용하지 않는다. "
                "응답은 지정 JSON 스키마만 반환한다.\n"
                f"region_name={region_payload['region_name']}\n"
                f"input={json.dumps(category_input, ensure_ascii=False)}"
            )
            for attempt in range(self.MAX_RETRY_COUNT):
                try:
                    output = self._generate_structured(
                        prompt,
                        GeminiCategorySummaryOutput,
                    )
                    metrics_by_category = {
                        item["category_key"]: item["metrics"]
                        for item in category_input
                    }
                    for summary_item in output.summaries:
                        selected_metrics = metrics_by_category.get(
                            summary_item.category_key,
                            [],
                        )
                        if selected_metrics:
                            summary_item.summary = self.compose_category_summary(
                                summary_item.category_key,
                                selected_metrics,
                            )
                except Exception as exc:
                    if attempt == self.MAX_RETRY_COUNT - 1:
                        raise GeminiSummaryError(
                            "Gemini 카테고리 요약 생성에 실패했습니다: "
                            f"{exc}"
                        ) from exc
                    time.sleep(2 ** (attempt + 1))
                    continue
                violations = self._category_summary_violations(
                    output=output,
                    category_input=category_input,
                )
                if not violations:
                    break
                if attempt == self.MAX_RETRY_COUNT - 1:
                    raise GeminiSummaryError(
                        "Gemini 카테고리 요약이 문장 규칙을 충족하지 못했습니다: "
                        + ", ".join(dict.fromkeys(violations))
                    )
                prompt += (
                    "\n이전 응답은 다음 이유로 사용할 수 없다: "
                    + ", ".join(dict.fromkeys(violations))
                    + ". 각 metric의 phrase를 사용해 다시 작성한다."
                )
            for item in output.summaries:
                item.mentioned_metrics = self._normalize_mentioned_metrics(
                    item.mentioned_metrics
                )
                allowed_metrics = next(
                    (
                        [metric["metric_key"] for metric in category["metrics"]]
                        for category in category_input
                        if category["category_key"] == item.category_key
                    ),
                    [],
                )
                item.mentioned_metrics = allowed_metrics
            summaries_by_category = {
                item.category_key: item for item in output.summaries
            }

        summaries = {}
        for category_key in selected_categories:
            item = summaries_by_category.get(category_key)
            if item is None:
                raise GeminiSummaryError("Gemini 카테고리 요약 응답이 불완전합니다.")
            summaries[category_key] = {
                "summary": item.summary,
                "mentioned_metrics": item.mentioned_metrics,
                "data_warning": item.data_warning,
            }

        return {
            "region_code": region_payload["region_code"],
            "region_name": region_payload["region_name"],
            "data_version": payload["calculation_version"],
            "summaries": summaries,
            "data_warning": any(item["data_warning"] for item in summaries.values()),
        }

    @classmethod
    def _category_summary_violations(
        cls,
        output: GeminiCategorySummaryOutput,
        category_input: list[dict],
    ) -> list[str]:
        expected_categories = [item["category_key"] for item in category_input]
        actual_categories = [item.category_key for item in output.summaries]
        violations: list[str] = []
        if sorted(actual_categories) != sorted(expected_categories):
            violations.append("요청한 카테고리와 응답 카테고리가 일치하지 않음")

        output_by_category = {item.category_key: item for item in output.summaries}
        for category in category_input:
            category_key = category["category_key"]
            item = output_by_category.get(category_key)
            if item is None:
                continue
            summary = item.summary.strip()
            violations.extend(cls._summary_violations(summary))
            if not summary.endswith(".") or ". " in summary:
                violations.append(f"'{category_key}' 요약이 한 문장이 아님")
            for metric in category["metrics"]:
                metric_key = metric["metric_key"]
                markers = cls.CATEGORY_METRIC_MARKERS.get(metric_key, ())
                if markers and not any(marker in summary for marker in markers):
                    violations.append(
                        f"'{category_key}' 요약에서 '{metric_key}' 대상 누락"
                    )
        return violations

    def _build_payload(
        self,
        db: Session,
        region_codes: list[str],
        contract_type: str | None = None,
    ) -> dict:
        regions = db.query(Region).filter(Region.region_code.in_(region_codes)).all()
        region_by_code = {region.region_code: region for region in regions}
        missing_codes = [code for code in region_codes if code not in region_by_code]
        if missing_codes:
            raise ValueError(
                f"존재하지 않는 지역 코드입니다: {', '.join(missing_codes)}"
            )

        calculation_version = (
            db.query(func.max(RegionMetricPercentileSnapshot.calculation_version))
            .filter(RegionMetricPercentileSnapshot.region_code.in_(region_codes))
            .scalar()
        )
        metric_rows = (
            db.query(RegionMetricPercentileSnapshot)
            .filter(
                RegionMetricPercentileSnapshot.region_code.in_(region_codes),
                RegionMetricPercentileSnapshot.calculation_version
                == calculation_version,
            )
            .all()
        )
        category_rows = (
            db.query(RegionCategoryPercentileSnapshot)
            .filter(
                RegionCategoryPercentileSnapshot.region_code.in_(region_codes),
                RegionCategoryPercentileSnapshot.calculation_version
                == calculation_version,
            )
            .all()
        )
        definitions = {item.metric_key: item for item in METRIC_DEFINITIONS}
        metrics_by_region: dict[str, list[dict]] = {code: [] for code in region_codes}
        categories_by_region: dict[str, list[dict]] = {
            code: [] for code in region_codes
        }
        population_candidates: dict[str, list[tuple[Decimal, dict]]] = {
            code: [] for code in region_codes
        }
        bus_rows = [
            row
            for row in metric_rows
            if row.metric_key == "commute_bus_passenger_density"
        ]
        bus_p50 = bus_p90 = Decimal("0")
        if bus_rows:
            bus_data_version = max(row.data_version for row in bus_rows)
            bus_values = (
                db.query(RegionMetricPercentileSnapshot.comparison_value)
                .filter(
                    RegionMetricPercentileSnapshot.metric_key
                    == "commute_bus_passenger_density",
                    RegionMetricPercentileSnapshot.calculation_version
                    == calculation_version,
                    RegionMetricPercentileSnapshot.data_version
                    == bus_data_version,
                )
                .all()
            )
            bus_p50, bus_p90 = TrafficScoreCalculator.bus_percentiles(
                [Decimal(value) for (value,) in bus_values]
            )

        for row in metric_rows:
            definition = definitions.get(row.metric_key)
            if definition is None:
                continue
            if definition.category_key == "housing":
                continue
            metric = {
                "category_key": definition.category_key,
                "metric_key": row.metric_key,
                "level": self._relative_level(
                    top_percent=row.top_percent,
                    direction=row.direction,
                ),
                "is_zero": row.display_value == 0,
                "display_value": float(row.display_value),
                # top_percent는 metric direction을 반영해 이미 좋은 값부터
                # 순위를 계산한 결과이므로 비교에서도 그대로 사용한다.
                "comparison_percentile": float(row.top_percent),
            }
            bus_congestion_tier = None
            if row.metric_key == "commute_bus_passenger_density":
                bus_congestion_tier = self._bus_congestion_tier(
                    density=Decimal(row.comparison_value),
                    top_percent=Decimal(row.top_percent),
                    p50=bus_p50,
                    p90=bus_p90,
                )
                metric["bus_congestion_tier"] = bus_congestion_tier
            metric["phrase"] = self._metric_phrase(
                metric_key=row.metric_key,
                level=metric["level"],
                is_zero=metric["is_zero"],
                bus_congestion_tier=bus_congestion_tier,
            )
            if definition.category_key == "population":
                population_candidates[row.region_code].append(
                    (Decimal(row.top_percent), metric)
                )
            else:
                metrics_by_region[row.region_code].append(metric)
        for row in category_rows:
            categories_by_region[row.region_code].append(
                {
                    "category_key": row.category_key,
                    "level": self._relative_level(
                        top_percent=row.top_percent,
                        direction="higher_is_better",
                    ),
                    "comparison_percentile": float(row.top_percent),
                }
            )

        return {
            "calculation_version": calculation_version,
            "regions": [
                {
                    "region_code": code,
                    "region_name": region_by_code[code].region_name,
                    "categories": categories_by_region[code],
                    "metrics": metrics_by_region[code],
                    "population_highlight": min(
                        population_candidates[code],
                        key=lambda item: item[0],
                        default=(Decimal("0"), None),
                    )[1],
                    "demographics_metrics": self._select_demographics_metrics(
                        population_candidates[code]
                    ),
                    "traffic": {
                        "available": True,
                        "basis": [
                            "commute_bus_passenger_density",
                            "subway_accessibility_score",
                        ],
                    },
                }
                for code in region_codes
            ],
        }

    @staticmethod
    def _relative_level(
        top_percent: Decimal | int | float,
        direction: str,
    ) -> str:
        percentile = Decimal(top_percent)
        if percentile <= Decimal("10"):
            level_index = 4
        elif percentile <= Decimal("30"):
            level_index = 3
        elif percentile <= Decimal("70"):
            level_index = 2
        elif percentile <= Decimal("90"):
            level_index = 1
        else:
            level_index = 0

        levels = ("very_low", "low", "average", "high", "very_high")
        if direction == "lower_is_better":
            level_index = 4 - level_index
        return levels[level_index]

    @staticmethod
    def _metric_salience(metric: dict) -> int:
        return {
            "very_high": 2,
            "very_low": 2,
            "high": 1,
            "low": 1,
            "average": 0,
        }[metric["level"]]

    @classmethod
    def _bus_congestion_tier(
        cls,
        density: Decimal,
        top_percent: Decimal,
        p50: Decimal,
        p90: Decimal,
    ) -> str:
        pressure = TrafficScoreCalculator.bus_pressure_score(density, p50, p90)
        penalty = TrafficScoreCalculator.BUS_MAX_PENALTY * pressure / Decimal(
            "100"
        )
        if penalty >= cls.BUS_HIGH_PENALTY_LIMIT:
            return "very_congested"
        if penalty >= cls.BUS_LOW_PENALTY_LIMIT:
            return "congested"
        if penalty > 0:
            return "slightly_penalized"
        # With no penalty, distinguish the lowest-density quartile from P25–P50.
        if top_percent <= Decimal("25"):
            return "quiet"
        return "not_congested"

    @staticmethod
    def _metric_phrase(
        metric_key: str,
        level: str,
        is_zero: bool,
        bus_congestion_tier: str | None = None,
    ) -> str:
        high = level in {"very_high", "high"}
        low = level in {"very_low", "low"}

        if metric_key == "cctv_count":
            if high:
                return "CCTV가 잘 갖춰진 편이에요."
            if low:
                return "CCTV가 다소 부족한 편이에요."
            return "CCTV 개수는 보통 수준이에요."

        if metric_key == "flood_event_count":
            if is_zero or low:
                return "침수 피해가 드문 편이에요."
            if high:
                return "침수 피해에 주의가 필요해요."
            return "침수 피해는 보통 수준이에요."

        if metric_key == "noise_construction_site_count":
            if is_zero or low:
                return "대규모 공사의 영향을 덜 받는 지역이에요."
            if high:
                return "대규모 공사의 영향을 받기 쉬운 지역이에요."
            return "대규모 공사의 영향은 평범한 수준이에요."

        if metric_key == "noise_complaint_count":
            if high:
                return "소음과 관련된 불편이 자주 나타나는 편이에요."
            if low:
                return "소음과 관련된 불편이 적은 편이에요."
            return "소음과 관련된 사소한 불편이 있을 수 있어요."

        facility_phrases = {
            "restaurant_count": "식당",
            "convenience_facility_count": "생활 편의시설",
            "medical_facility_count": "의료시설",
            "education_leisure_facility_count": "여가·교육시설",
        }
        facility = facility_phrases.get(metric_key)
        if facility is not None:
            if high:
                return f"{facility}이 잘 갖춰진 편이에요."
            if low:
                return f"{facility}이 다소 부족한 편이에요."
            return f"{facility}은 보통 수준이에요."

        if metric_key == "commute_bus_passenger_density":
            if bus_congestion_tier is not None:
                return {
                    "very_congested": "출퇴근 시간대 버스 이용객이 많아 매우 혼잡해요.",
                    "congested": "출퇴근 시간대 버스 이용객이 많아 혼잡해요.",
                    "slightly_penalized": "출퇴근 시간대 버스 이용객은 많은 편이에요.",
                    "not_congested": (
                        "출퇴근 시간대 버스 이용객 수는 보통 수준이지만 "
                        "혼잡하지는 않아요."
                    ),
                    "quiet": "출퇴근 시간대 버스 이용객 수가 적고 한적해요.",
                }[bus_congestion_tier]
            if high:
                return "출퇴근 시간대 버스 이용객이 많은 편이에요."
            if low:
                return "출퇴근 시간대 버스 이용객이 비교적 적은 편이에요."
            return "출퇴근 시간대 버스 이용객은 보통 수준이에요."

        if metric_key == "subway_accessibility_score":
            if high:
                return "지하철 접근성이 좋은 편이에요."
            if low:
                return "지하철 이용이 다소 제한적인 지역이에요."
            return "지하철 접근성은 보통 수준이에요."

        population_phrases = {
            "population_age_under_20_ratio": ("20세 미만이", "20세 미만"),
            "population_age_20_39_ratio": ("20·30대가", "20·30대"),
            "population_age_40_59_ratio": ("40·50대가", "40·50대"),
            "population_age_60_79_ratio": ("60·70대가", "60·70대"),
            "population_age_80_plus_ratio": ("80대 이상이", "80대 이상"),
            "population_domestic_ratio": ("내국인이", "내국인"),
            "population_foreign_ratio": ("외국인이", "외국인"),
        }
        population = population_phrases.get(metric_key)
        if population is not None:
            subject, label = population
            if high:
                return f"{subject} 많이 거주하는 편이에요."
            if low:
                return f"{subject} 적게 거주하는 편이에요."
            return f"{label} 거주 분포는 보통 수준이에요."

        raise ValueError(f"지원하지 않는 요약 metric입니다: {metric_key}")

    @classmethod
    def _build_comparison_payload(cls, payload: dict) -> dict:
        required_difference = cls._required_difference(payload["regions"])
        comparison_regions = []
        for region in payload["regions"]:
            categories = [
                {
                    "category_key": category["category_key"],
                    "level": category["level"],
                    "phrase": cls._category_phrase(
                        category["category_key"],
                        category["level"],
                    ),
                    "evidence_metric_keys": [
                        definition.metric_key
                        for definition in METRIC_DEFINITIONS
                        if definition.category_key == category["category_key"]
                    ],
                }
                for category in region["categories"]
            ]
            comparison_regions.append(
                {
                    "region_code": region["region_code"],
                    "region_name": region["region_name"],
                    "categories": categories,
                }
            )
        return {
            "regions": comparison_regions,
            "required_difference": required_difference,
        }

    @classmethod
    def _required_difference(cls, regions: list[dict]) -> dict:
        category_candidates: list[tuple[float, str, list[tuple[str, float]]]] = []
        for category_key in ("safety", "convenience", "noise", "traffic"):
            positions = []
            for region in regions:
                category = next(
                    (
                        item
                        for item in region["categories"]
                        if item["category_key"] == category_key
                    ),
                    None,
                )
                if category is not None:
                    positions.append(
                        (
                            region["region_name"],
                            category["comparison_percentile"],
                        )
                    )
            if len(positions) == len(regions):
                spread = max(value for _, value in positions) - min(
                    value for _, value in positions
                )
                category_candidates.append((spread, category_key, positions))

        if not category_candidates:
            raise ValueError("비교할 수 있는 지역 카테고리 정보가 없습니다.")

        _, category_key, positions = max(category_candidates, key=lambda item: item[0])
        best_value = min(value for _, value in positions)
        worst_value = max(value for _, value in positions)
        best_regions = [name for name, value in positions if value == best_value]
        worst_regions = [name for name, value in positions if value == worst_value]

        if best_value == worst_value:
            raise ValueError("선택한 지역 사이에서 비교할 차이를 찾을 수 없습니다.")

        if len(regions) == 3 and len(best_regions) == len(worst_regions) == 1:
            sorted_positions = sorted(positions, key=lambda item: item[1])
            best_gap = sorted_positions[1][1] - sorted_positions[0][1]
            worst_gap = sorted_positions[2][1] - sorted_positions[1][1]
        else:
            best_gap = worst_gap = 0

        additive_sentence = None
        focus_subject = None
        if len(regions) == 3 and best_gap > worst_gap:
            focus_region = best_regions[0]
            focus_subject = focus_region
            sentence = cls._difference_sentence(
                category_key,
                focus_region,
                "다른 두 동에 비해",
                weaker=False,
            )
            additive_sentence = cls._difference_sentence(
                category_key,
                focus_region,
                "다른 두 동에 비해",
                weaker=False,
                additive=True,
            )
            comparison_group = [name for name, _ in positions if name != focus_region]
        elif (
            len(worst_regions) == 1
            and len(regions) == 3
            and category_key == "convenience"
        ):
            focus_region = worst_regions[0]
            comparison_group = [name for name, _ in positions if name != focus_region]
            focus_subject = f"{comparison_group[0]}과 {comparison_group[1]}"
            sentence = cls._stronger_group_sentence(
                category_key,
                focus_region,
                comparison_group,
            )
            additive_sentence = cls._stronger_group_sentence(
                category_key,
                focus_region,
                comparison_group,
                additive=True,
            )
        elif len(worst_regions) == 1 and len(regions) == 3:
            focus_region = worst_regions[0]
            focus_subject = focus_region
            comparison_group = [name for name, _ in positions if name != focus_region]
            sentence = cls._difference_sentence(
                category_key,
                focus_region,
                "나머지 동에 비해",
                weaker=True,
            )
            additive_sentence = cls._difference_sentence(
                category_key,
                focus_region,
                "나머지 동에 비해",
                weaker=True,
                additive=True,
            )
        elif len(worst_regions) == 1:
            focus_region = best_regions[0]
            focus_subject = focus_region
            comparison_group = worst_regions
            relation = f"{worst_regions[0]}에 비해"
            sentence = cls._difference_sentence(
                category_key,
                focus_region,
                relation,
                weaker=False,
            )
            additive_sentence = cls._difference_sentence(
                category_key,
                focus_region,
                relation,
                weaker=False,
                additive=True,
            )
        else:
            focus_region = best_regions[0]
            focus_subject = focus_region
            comparison_group = worst_regions
            relation = (
                f"{worst_regions[0]}에 비해"
                if len(regions) == 2
                else "나머지 동에 비해"
            )
            sentence = cls._difference_sentence(
                category_key,
                focus_region,
                relation,
                weaker=False,
            )
            additive_sentence = cls._difference_sentence(
                category_key,
                focus_region,
                relation,
                weaker=False,
                additive=True,
            )

        context_sentence = None
        if len(comparison_group) == 2 and category_key != "convenience":
            region_group = f"{comparison_group[0]}과 {comparison_group[1]}은"
            if category_key == "traffic":
                context_sentence = f"{region_group} 교통 여건이 비슷한 편이에요."
            else:
                category_label = {
                    "safety": "안전 측면",
                    "noise": "소음 부담 측면",
                }[category_key]
                context_sentence = (
                    f"{region_group} {category_label}에서 비슷한 편이에요."
                )

        return {
            "category_key": category_key,
            "focus_subject": focus_subject,
            "context_sentence": context_sentence,
            "sentence": sentence,
            "additive_sentence": additive_sentence,
            "common_sentences": cls._common_category_sentences(regions),
        }

    @classmethod
    def _stronger_group_sentence(
        cls,
        category_key: str,
        weaker_region: str,
        stronger_regions: list[str],
        additive: bool = False,
    ) -> str:
        phrases = {
            "safety": "안전 측면에서 양호해요.",
            "convenience": "생활 편의시설 접근성이 좋아요.",
            "noise": "소음 부담이 적은 편이에요.",
            "traffic": "교통 여건이 상대적으로 좋아요.",
        }
        if additive:
            additive_phrases = {
                "safety": "안전 측면에서도",
                "convenience": "생활 편의시설 접근성도",
                "noise": "소음 부담도",
                "traffic": "교통 여건도",
            }
            predicate = {
                "safety": "양호해요.",
                "convenience": "좋아요.",
                "noise": "적은 편이에요.",
                "traffic": "상대적으로 좋아요.",
            }
            return (
                f"{additive_phrases[category_key]} {weaker_region}보다 "
                f"{predicate[category_key]}"
            )
        return (
            f"{weaker_region}에 비해 {stronger_regions[0]}과 "
            f"{stronger_regions[1]}은 {phrases[category_key]}"
        )

    @classmethod
    def _common_category_sentences(cls, regions: list[dict]) -> list[str]:
        clauses = []
        for category_key in ("noise", "safety", "traffic", "convenience"):
            categories = []
            for region in regions:
                category = next(
                    (
                        item
                        for item in region["categories"]
                        if item["category_key"] == category_key
                    ),
                    None,
                )
                if category is not None:
                    categories.append(category)
            if len(categories) != len(regions):
                continue
            percentiles = {
                category["comparison_percentile"] for category in categories
            }
            if len(percentiles) != 1:
                continue
            clauses.append(
                cls._common_category_clause(
                    category_key,
                    categories[0]["level"],
                )
            )
        if not clauses:
            return []
        continuing = [clause[0] for clause in clauses[:-1]]
        ending = clauses[-1][1]
        return ["세 동 모두 " + ", ".join([*continuing, ending])]

    @staticmethod
    def _common_category_clause(category_key: str, level: str) -> tuple[str, str]:
        high = level in {"very_high", "high"}
        low = level in {"very_low", "low"}
        phrases = {
            "convenience": (
                ("생활 편의시설 접근성이 좋고", "생활 편의시설 접근성이 좋아요."),
                (
                    "생활 편의시설은 보통 수준이고",
                    "생활 편의시설은 보통 수준이에요.",
                ),
                (
                    "생활 편의시설이 다소 부족하고",
                    "생활 편의시설이 다소 부족해요.",
                ),
            ),
            "safety": (
                ("안전 측면에서 양호하고", "안전 측면에서 양호한 편이에요."),
                ("안전은 보통 수준이고", "안전은 보통 수준이에요."),
                ("안전에 주의가 필요하고", "안전에 주의가 필요해요."),
            ),
            "noise": (
                ("소음 부담이 적고", "소음 부담이 적은 편이에요."),
                (
                    "소음 부담은 평범한 수준이고",
                    "소음 부담은 평범한 수준이에요.",
                ),
                ("소음에 주의가 필요하고", "소음에 주의가 필요해요."),
            ),
            "traffic": (
                (
                    "교통 여건이 양호하고",
                    "교통 여건이 양호한 편이에요.",
                ),
                (
                    "교통 여건은 보통 수준이고",
                    "교통 여건은 보통 수준이에요.",
                ),
                (
                    "교통 여건이 다소 아쉽고",
                    "교통 여건이 다소 아쉬운 편이에요.",
                ),
            ),
        }
        positive, average, caution = phrases[category_key]
        if high:
            return positive
        if low:
            return caution
        return average

    @staticmethod
    def _difference_sentence(
        category_key: str,
        region_name: str,
        relation: str,
        weaker: bool,
        additive: bool = False,
    ) -> str:
        phrases = {
            "safety": (
                "안전에 조금 더 주의가 필요해요.",
                "안전 측면에서 상대적으로 양호한 편이에요.",
            ),
            "convenience": (
                "생활 편의시설이 상대적으로 부족해요.",
                "생활 편의시설 접근성이 좋아요.",
            ),
            "noise": (
                "소음에 조금 더 주의가 필요해요.",
                "소음 부담이 상대적으로 적은 편이에요.",
            ),
            "traffic": (
                "교통 여건이 상대적으로 아쉬운 편이에요.",
                "교통 여건이 상대적으로 좋은 편이에요.",
            ),
        }
        if additive:
            subject = {
                "safety": "안전 측면에서도",
                "convenience": (
                    "생활 편의시설도" if weaker else "생활 편의시설 접근성도"
                ),
                "noise": "소음 측면에서도" if weaker else "소음 부담도",
                "traffic": "교통 여건도",
            }[category_key]
            predicate = {
                "safety": (
                    "조금 더 주의가 필요해요.",
                    "상대적으로 양호한 편이에요.",
                ),
                "convenience": (
                    "상대적으로 부족해요.",
                    "좋아요.",
                ),
                "noise": (
                    "조금 더 주의가 필요해요.",
                    "상대적으로 적은 편이에요.",
                ),
                "traffic": (
                    "상대적으로 아쉬운 편이에요.",
                    "상대적으로 좋은 편이에요.",
                ),
            }[category_key][0 if weaker else 1]
            comparative = relation.removesuffix("에 비해") + "보다"
            return f"{subject} {comparative} {predicate}"
        phrase = phrases[category_key][0 if weaker else 1]
        return f"{region_name}은 {relation} {phrase}"

    @staticmethod
    def _required_comparison_summary(required_difference: dict) -> str:
        return " ".join(
            sentence
            for sentence in [
                required_difference.get("context_sentence"),
                required_difference["sentence"],
                *required_difference.get("common_sentences", []),
            ]
            if sentence
        )

    @staticmethod
    def _category_phrase(category_key: str, level: str) -> str:
        high = level in {"very_high", "high"}
        low = level in {"very_low", "low"}

        phrases = {
            "convenience": (
                "생활 편의시설 접근성이 좋아요.",
                "생활 편의시설은 보통 수준이에요.",
                "생활 편의시설이 다소 부족해요.",
            ),
            "safety": (
                "안전 측면에서 양호한 편이에요.",
                "안전 측면은 보통 수준이에요.",
                "안전에 주의가 필요해요.",
            ),
            "noise": (
                "소음 부담이 적은 편이에요.",
                "소음 부담은 평범한 수준이에요.",
                "소음에 주의가 필요해요.",
            ),
            "traffic": (
                "교통 여건이 양호한 편이에요.",
                "교통 여건은 보통 수준이에요.",
                "교통 여건이 다소 아쉬운 편이에요.",
            ),
        }
        positive, average, caution = phrases[category_key]
        if high:
            return positive
        if low:
            return caution
        return average

    @classmethod
    def _summary_violations(
        cls,
        summary: str,
        required_region_names: list[str] | None = None,
        required_difference_sentence: str | None = None,
        required_context_sentence: str | None = None,
        required_summary: str | None = None,
    ) -> list[str]:
        violations = [
            f"금지어 '{term}' 사용"
            for term in cls.FORBIDDEN_SUMMARY_TERMS
            if term in summary
        ]
        if summary.count("입니다") > 1 or (
            "입니다" in summary and not summary.endswith("입니다.")
        ):
            violations.append("종결어미 '입니다'를 중간 절에 사용")
        if re.search(r"(?:이에요|예요|해요)(?:고|와|과|,)", summary):
            violations.append("해요체 종결어미를 중간 절에 사용")
        if "이며 같이 " in summary:
            violations.append("부자연스러운 연결어 '같이' 사용")
        for region_name in required_region_names or []:
            if region_name not in summary:
                violations.append(f"지역 이름 '{region_name}' 누락")
        if (
            required_difference_sentence is not None
            and required_difference_sentence not in summary
        ):
            violations.append("지역 간 차이 문장 누락")
        if (
            required_context_sentence is not None
            and required_context_sentence not in summary
        ):
            violations.append("비교 대상 지역의 공통 문장 누락")
        if required_summary is not None and summary.strip() != required_summary:
            violations.append("지정되지 않은 비교 문장 추가 또는 문장 순서 변경")
        return violations

    @classmethod
    def repair_summary_grammar(
        cls,
        summary: str,
        metric_phrases: list[str] | None = None,
    ) -> str:
        repaired = summary
        for malformed, replacement in cls.GRAMMAR_REPLACEMENTS:
            repaired = repaired.replace(malformed, replacement)
        repaired = repaired.replace("이며 같이 ", "이고 ")
        repaired = repaired.replace("이고 같이 ", "이고 ")

        predicate_subjects: dict[str, list[tuple[str, str]]] = {}
        for phrase in metric_phrases or []:
            match = re.fullmatch(
                r"(?P<subject>.+?)(?P<particle>은|는|이|가) "
                r"(?P<predicate>.+?)(?:입니다|이에요|예요)\.",
                phrase.strip(),
            )
            if match is None:
                continue
            predicate_subjects.setdefault(match.group("predicate"), []).append(
                (match.group("subject"), match.group("particle"))
            )

        for predicate, subjects in predicate_subjects.items():
            if predicate == "보통 수준":
                continue
            if len(subjects) < 2:
                continue
            occurrences = []
            for subject, particle in subjects:
                targets = (
                    f"{subject}{particle} {predicate}",
                    f"{subject}도 {predicate}",
                )
                matched = next(
                    (target for target in targets if target in repaired),
                    None,
                )
                if matched is not None:
                    occurrences.append(
                        (repaired.find(matched), matched, subject, particle)
                    )
            occurrences.sort()
            if len(occurrences) < 2:
                continue
            pattern = re.escape(occurrences[0][1])
            for _, target, _, _ in occurrences[1:]:
                pattern += rf"(?:이며|이고),?\s+{re.escape(target)}"
            if re.search(pattern, repaired) is None:
                continue
            subject_names = [item[2] for item in occurrences]
            last_particle = occurrences[-1][3]
            if len(subject_names) == 2:
                joined_subjects = (
                    f"{subject_names[0]}{cls._subject_conjunction(subject_names[0])} "
                    f"{subject_names[1]}{last_particle}"
                )
            else:
                joined_subjects = (
                    ", ".join(subject_names[:-2])
                    + (", " if len(subject_names) > 2 else "")
                    + f"{subject_names[-2]}"
                    + cls._subject_conjunction(subject_names[-2])
                    + f" {subject_names[-1]}{last_particle}"
                )
            repaired = re.sub(
                pattern,
                f"{joined_subjects} {predicate}",
                repaired,
                count=1,
            )
        return repaired

    @staticmethod
    def _subject_conjunction(subject: str) -> str:
        last_character = subject.rstrip()[-1]
        if "가" <= last_character <= "힣":
            has_final_consonant = (ord(last_character) - ord("가")) % 28 != 0
            return "과" if has_final_consonant else "와"
        return "와"

    @classmethod
    def compose_demographics_summary(cls, metric_phrases: list[str]) -> str:
        age_phrases = [
            phrase
            for phrase in metric_phrases
            if "외국인" not in phrase
        ][: cls.MAX_SUMMARY_METRICS]
        foreign_phrase = next(
            (phrase for phrase in metric_phrases if "외국인" in phrase),
            None,
        )
        if not age_phrases and foreign_phrase is None:
            return cls.BALANCED_DEMOGRAPHICS_SUMMARY
        if len(age_phrases) == 2:
            first = age_phrases[0]
            combined = f"{cls._as_connected_clause(first)} {age_phrases[1]}"
            age_summary = cls.repair_summary_grammar(
                combined,
                metric_phrases=age_phrases,
            )
        elif age_phrases:
            age_summary = age_phrases[0]
        else:
            age_summary = cls.BALANCED_DEMOGRAPHICS_SUMMARY

        if foreign_phrase is None:
            return age_summary
        return f"{age_summary} {foreign_phrase}"

    @classmethod
    def compose_category_summary(
        cls,
        category_key: str,
        metrics: list[dict],
    ) -> str:
        if not metrics:
            raise ValueError("카테고리 요약 metric이 최소 1개 필요합니다.")
        metric_order = {
            "noise": (
                "noise_construction_site_count",
                "noise_complaint_count",
            ),
            "safety": ("flood_event_count", "cctv_count"),
            "convenience": (
                "convenience_facility_count",
                "medical_facility_count",
                "education_leisure_facility_count",
                "restaurant_count",
            ),
            "traffic": (
                "subway_accessibility_score",
                "commute_bus_passenger_density",
            ),
        }.get(category_key)
        if metric_order is None:
            raise ValueError(f"지원하지 않는 카테고리입니다: {category_key}")
        order = {metric_key: index for index, metric_key in enumerate(metric_order)}
        selected = sorted(
            metrics[: cls.MAX_SUMMARY_METRICS],
            key=lambda metric: order.get(metric["metric_key"], len(order)),
        )
        if category_key == "traffic":
            return cls._compose_traffic_summary(selected)
        if category_key in {"safety", "convenience"} and all(
            metric["level"] == "average" for metric in selected
        ):
            return cls._compose_all_average_summary(selected)
        phrases = [metric["phrase"] for metric in selected]
        if len(phrases) == 1:
            return phrases[0]
        separator = ", " if category_key == "convenience" else " "
        first_clause = (
            cls._as_contrast_clause(phrases[0])
            if cls._has_contrasting_metrics(selected)
            else cls._as_connected_clause(phrases[0])
        )
        combined = f"{first_clause}{separator}{phrases[1]}"
        return cls.repair_summary_grammar(
            combined,
            metric_phrases=phrases,
        )

    @classmethod
    def _compose_traffic_summary(cls, metrics: list[dict]) -> str:
        if len(metrics) == 1:
            return metrics[0]["phrase"]

        subway, bus = metrics
        subway_phrase = subway["phrase"]
        if subway_phrase == "지하철 이용이 다소 제한적인 지역이에요.":
            subway_phrase = "지하철 이용이 다소 제한적이에요."

        bus_tier = bus.get("bus_congestion_tier")
        bus_negative = bus_tier in {
            "slightly_penalized", "congested", "very_congested"
        } or (
            bus_tier is None and bus["level"] in {"high", "very_high"}
        )
        subway_negative = subway["level"] in {"low", "very_low"}
        contrast = (
            subway_negative and not bus_negative
        ) or (not subway_negative and bus_negative)
        first_clause = (
            cls._as_contrast_clause(subway_phrase)
            if contrast
            else cls._as_connected_clause(subway_phrase)
        )
        bus_phrase = bus["phrase"].replace(
            "보통 수준이지만 혼잡하지는 않아요.",
            "보통 수준이라 혼잡하지는 않아요.",
        )
        return f"{first_clause} {bus_phrase}"

    @classmethod
    def _has_contrasting_metrics(cls, metrics: list[dict]) -> bool:
        if len(metrics) != 2:
            return False

        polarities = []
        for metric in metrics:
            direction = cls.METRIC_DIRECTIONS.get(metric["metric_key"])
            if direction not in {"higher_is_better", "lower_is_better"}:
                return False
            level = metric["level"]
            if metric.get("is_zero"):
                polarities.append(1 if direction == "lower_is_better" else -1)
            elif level in {"very_high", "high"}:
                polarities.append(1 if direction == "higher_is_better" else -1)
            elif level in {"very_low", "low"}:
                polarities.append(-1 if direction == "higher_is_better" else 1)
            else:
                polarities.append(0)
        return polarities[0] != polarities[1]

    @classmethod
    def _compose_all_average_summary(cls, metrics: list[dict]) -> str:
        subjects = [
            cls.AVERAGE_METRIC_SUBJECTS[metric["metric_key"]]
            for metric in metrics
        ]
        first, second = subjects
        return (
            f"{first}{cls._subject_conjunction(first)} {second}"
            f"{cls._topic_particle(second)} 모두 보통 수준이에요."
        )

    @staticmethod
    def _topic_particle(subject: str) -> str:
        last_character = subject.rstrip()[-1]
        if "가" <= last_character <= "힣":
            has_final_consonant = (ord(last_character) - ord("가")) % 28 != 0
            return "은" if has_final_consonant else "는"
        return "는"

    @staticmethod
    def _as_contrast_clause(phrase: str) -> str:
        endings = (
            ("지역이에요.", "지역이지만"),
            ("편이에요.", "편이지만"),
            ("보통 수준이에요.", "보통 수준이지만"),
            ("필요해요.", "필요하지만"),
            ("있어요.", "있지만"),
            ("없어요.", "없지만"),
            ("해요.", "하지만"),
            ("이에요.", "이지만"),
            ("예요.", "지만"),
        )
        for ending, replacement in endings:
            if phrase.endswith(ending):
                return phrase.removesuffix(ending) + replacement
        raise ValueError("카테고리 기본 문장의 종결 형식이 올바르지 않습니다.")

    @staticmethod
    def _as_connected_clause(phrase: str) -> str:
        endings = (
            ("보통 수준이에요.", "보통 수준이고"),
            ("아니에요.", "아니지만"),
            ("있어요.", "있고"),
            ("없어요.", "없고"),
            ("필요해요.", "필요하고"),
            ("해요.", "하고"),
            ("이에요.", "이고"),
            ("예요.", "이고"),
            ("아닙니다.", "아니고"),
            ("있습니다.", "있고"),
            ("없습니다.", "없고"),
            ("필요합니다.", "필요하고"),
            ("합니다.", "하고"),
            ("입니다.", "이고"),
        )
        for ending, replacement in endings:
            if phrase.endswith(ending):
                return phrase.removesuffix(ending) + replacement
        raise ValueError("카테고리 기본 문장의 종결 형식이 올바르지 않습니다.")

    @classmethod
    def _select_demographics_metrics(
        cls,
        candidates: list[tuple[Decimal, dict]],
    ) -> list[dict]:
        age_metrics = [
            metric
            for _, metric in candidates
            if metric["metric_key"] in cls.AGE_METRIC_KEYS
        ]
        selected = []
        if age_metrics and not all(
            metric["level"] == "average" for metric in age_metrics
        ):
            highest = max(age_metrics, key=lambda metric: metric["display_value"])
            lowest = min(age_metrics, key=lambda metric: metric["display_value"])
            if highest["metric_key"] != lowest["metric_key"]:
                high_summary_metric = dict(highest)
                high_summary_metric["level"] = "high"
                high_summary_metric["phrase"] = cls._metric_phrase(
                    metric_key=highest["metric_key"],
                    level="high",
                    is_zero=highest["is_zero"],
                )
                low_summary_metric = dict(lowest)
                low_summary_metric["level"] = "low"
                low_summary_metric["phrase"] = cls._metric_phrase(
                    metric_key=lowest["metric_key"],
                    level="low",
                    is_zero=lowest["is_zero"],
                )
                selected.extend([high_summary_metric, low_summary_metric])

        foreign_metric = next(
            (
                metric
                for _, metric in candidates
                if metric["metric_key"] == "population_foreign_ratio"
            ),
            None,
        )
        if foreign_metric is not None:
            rounded_ratio = round_population_ratio(foreign_metric["display_value"])
            foreign_phrase = cls._foreign_resident_phrase(rounded_ratio)
            if foreign_phrase is not None:
                foreign_summary_metric = dict(foreign_metric)
                foreign_summary_metric["display_value"] = float(rounded_ratio)
                foreign_summary_metric["phrase"] = foreign_phrase
                selected.append(foreign_summary_metric)
        return selected

    @staticmethod
    def _foreign_resident_phrase(foreign_ratio: Decimal) -> str | None:
        if foreign_ratio < Decimal("1.0"):
            return None
        if foreign_ratio < Decimal("3.0"):
            return "다른 지역에 비해 외국인이 조금 더 거주하는 편이에요."
        return "다른 지역에 비해 외국인이 많이 거주하는 편이에요."

    @staticmethod
    def _comparison_mentioned_metrics(
        summary: str,
        mentioned_metrics: list[str],
    ) -> list[str]:
        markers = {
            "생활 편의": "convenience",
            "안전": "safety",
            "소음": "noise",
            "버스 이용": "traffic",
            "지하철": "traffic",
            "거주": "population",
        }
        categories = {
            category_key
            for marker, category_key in markers.items()
            if marker in summary
        }
        allowed = {
            definition.metric_key
            for definition in METRIC_DEFINITIONS
            if definition.category_key in categories
        }
        normalized = [
            metric_key for metric_key in mentioned_metrics if metric_key in allowed
        ]
        if normalized:
            return normalized
        return [
            definition.metric_key
            for definition in METRIC_DEFINITIONS
            if definition.metric_key in allowed
        ]

    @staticmethod
    def _normalize_mentioned_metrics(mentioned_metrics: list[str]) -> list[str]:
        aliases = {
            alias: definition.metric_key
            for definition in METRIC_DEFINITIONS
            for alias in (definition.metric_key, definition.display_name)
        }
        normalized = []
        for value in mentioned_metrics:
            metric_key = aliases.get(value)
            if metric_key is not None and metric_key not in normalized:
                normalized.append(metric_key)
        return normalized
