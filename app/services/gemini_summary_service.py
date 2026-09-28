import json
import time
from decimal import Decimal

from google import genai
from google.genai import types
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.constants.metric_definition import METRIC_DEFINITIONS
from app.models.region import Region
from app.models.region_category_percentile_snapshot import RegionCategoryPercentileSnapshot
from app.models.region_metric_percentile_snapshot import RegionMetricPercentileSnapshot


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
    DEFAULT_CATEGORY_KEYS = (
        "noise",
        "safety",
        "convenience",
        "traffic",
        "housing",
        "demographics",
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
    def build(self, db: Session, region_codes: list[str]) -> GeminiSummaryOutput:
        if len(region_codes) not in {1, 2, 3}:
            raise ValueError("지역은 1개에서 3개까지 선택할 수 있습니다.")
        if len(set(region_codes)) != len(region_codes):
            raise ValueError("같은 지역을 중복 선택할 수 없습니다.")
        if not settings.GEMINI_API_KEY or not settings.GEMINI_FILE_SEARCH_STORE_NAME:
            raise GeminiSummaryError("Gemini RAG 설정이 완료되지 않았습니다.")

        payload = self._build_payload(db=db, region_codes=region_codes)
        task_type = "single_summary" if len(region_codes) == 1 else "comparison_summary"
        prompt = (
            "업로드된 Noroon 지역 요약 규칙을 반드시 따른다. "
            "입력 JSON의 데이터 외 사실을 만들지 않는다. "
            "교통은 출퇴근 시간대 버스 이용 밀도만 해석하며 혼잡도·노선 수·지하철 접근성을 추정하지 않는다. "
            "이 요약은 수치·순위 나열이 아니라 객관 데이터로 지역 성격을 풀어 쓰는 글이다. "
            "같은 지표 또는 카테고리가 강점인 지역은 반드시 묶어 말한다. "
            "예를 들어 두 지역의 CCTV가 모두 높으면 각 지역을 따로 반복하지 말고 "
            "'A동과 B동은 CCTV가 많아 안전 측면에서 강점이 있습니다'처럼 쓴다. "
            "같은 차원의 '매우 많음'과 '많음' 차이를 반복하지 않는다. "
            "인구 구성은 payload의 population_highlight만 사용하고, 전체 요약에서 연령대 하나만 언급한다. "
            "'환경을 공유합니다' 같은 보고서 표현 대신 자연스러운 한국어를 쓴다. "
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
                return output
            except Exception as exc:
                is_rate_limited = "RESOURCE_EXHAUSTED" in str(exc)
                if not is_rate_limited or attempt == self.MAX_RETRY_COUNT - 1:
                    raise GeminiSummaryError("Gemini 요약 생성에 실패했습니다.") from exc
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

        payload = self._build_payload(db=db, region_codes=[region_code])
        region_payload = payload["regions"][0]
        summaries_by_category: dict[str, GeminiCategorySummaryItem] = {}
        gemini_categories = list(selected_categories)

        if gemini_categories:
            if not settings.GEMINI_API_KEY or not settings.GEMINI_FILE_SEARCH_STORE_NAME:
                raise GeminiSummaryError("Gemini RAG 설정이 완료되지 않았습니다.")
            category_input = []
            for category_key in gemini_categories:
                item = {"category_key": category_key}
                if category_key == "demographics":
                    item["metrics"] = region_payload["demographics_metrics"]
                else:
                    item["metrics"] = [
                        metric for metric in region_payload["metrics"]
                        if metric["category_key"] == category_key
                    ]
                    item["category"] = next(
                        (category for category in region_payload["categories"] if category["category_key"] == category_key),
                        None,
                    )
                category_input.append(item)

            prompt = (
                "업로드된 Noroon 지역 요약 규칙을 반드시 따른다. "
                "각 category_key마다 1~2문장 한국어 요약을 만들고 다른 카테고리 이야기를 섞지 않는다. "
                "입력 JSON 외 사실을 만들지 않는다. 소음은 공사 환경 안정성·소음 환경 쾌적성으로 긍정적으로 표현한다. "
                "교통은 출퇴근 시간대 버스 이용 밀도로만 설명하며 혼잡도·노선 수·지하철 접근성을 추정하지 않는다. "
                "주거비는 주택 유형별 대표 월세만 설명한다. "
                "정확한 숫자, 퍼센트, 순위, 단위를 절대 문장에 쓰지 말고 '많은 편', '적은 편', '높은 편'처럼 풀어 쓴다. "
                "카테고리마다 가장 의미 있는 지표를 최대 2개만 언급하되, 주거비와 인구는 최대 3개까지 언급할 수 있다. "
                "응답은 지정 JSON 스키마만 반환한다.\n"
                f"region_name={region_payload['region_name']}\n"
                f"input={json.dumps(category_input, ensure_ascii=False)}"
            )
            try:
                output = self._generate_structured(
                    prompt,
                    GeminiCategorySummaryOutput,
                )
            except Exception as exc:
                raise GeminiSummaryError("Gemini 카테고리 요약 생성에 실패했습니다.") from exc
            for item in output.summaries:
                item.mentioned_metrics = self._normalize_mentioned_metrics(
                    item.mentioned_metrics
                )
            summaries_by_category = {item.category_key: item for item in output.summaries}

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

    def _build_payload(self, db: Session, region_codes: list[str]) -> dict:
        regions = db.query(Region).filter(Region.region_code.in_(region_codes)).all()
        region_by_code = {region.region_code: region for region in regions}
        missing_codes = [code for code in region_codes if code not in region_by_code]
        if missing_codes:
            raise ValueError(f"존재하지 않는 지역 코드입니다: {', '.join(missing_codes)}")

        calculation_version = (
            db.query(func.max(RegionMetricPercentileSnapshot.calculation_version))
            .filter(RegionMetricPercentileSnapshot.region_code.in_(region_codes))
            .scalar()
        )
        metric_rows = (
            db.query(RegionMetricPercentileSnapshot)
            .filter(
                RegionMetricPercentileSnapshot.region_code.in_(region_codes),
                RegionMetricPercentileSnapshot.calculation_version == calculation_version,
            )
            .all()
        )
        category_rows = (
            db.query(RegionCategoryPercentileSnapshot)
            .filter(
                RegionCategoryPercentileSnapshot.region_code.in_(region_codes),
                RegionCategoryPercentileSnapshot.calculation_version == calculation_version,
            )
            .all()
        )
        definitions = {item.metric_key: item for item in METRIC_DEFINITIONS}
        metrics_by_region: dict[str, list[dict]] = {code: [] for code in region_codes}
        categories_by_region: dict[str, list[dict]] = {code: [] for code in region_codes}
        population_candidates: dict[str, list[dict]] = {code: [] for code in region_codes}

        for row in metric_rows:
            definition = definitions.get(row.metric_key)
            if definition is None:
                continue
            metric = {
                "category_key": definition.category_key,
                "metric_key": row.metric_key,
                "label": definition.display_name,
                "value": self._number(row.display_value),
                "unit": definition.unit,
                "top_percent": self._number(row.top_percent),
                "direction": row.direction,
                "is_zero_value": row.display_value == 0,
            }
            if definition.category_key == "population":
                population_candidates[row.region_code].append(metric)
            else:
                metrics_by_region[row.region_code].append(metric)
        for row in category_rows:
            categories_by_region[row.region_code].append(
                {
                    "category_key": row.category_key,
                    "score": self._number(row.category_score),
                    "top_percent": self._number(row.top_percent),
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
                        key=lambda item: item["top_percent"],
                        default=None,
                    ),
                    "demographics_metrics": sorted(
                        population_candidates[code],
                        key=lambda item: item["top_percent"],
                    )[:3],
                    "traffic": {
                        "available": True,
                        "basis": "commute_bus_passenger_density",
                    },
                }
                for code in region_codes
            ],
        }

    @staticmethod
    def _number(value: Decimal | int | float) -> float:
        return float(value)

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
