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


class GeminiSummaryService:
    MAX_RETRY_COUNT = 3
    def build(self, db: Session, region_codes: list[str]) -> GeminiSummaryOutput:
        if len(region_codes) not in {1, 3}:
            raise ValueError("지역은 1개 또는 3개만 선택할 수 있습니다.")
        if len(set(region_codes)) != len(region_codes):
            raise ValueError("같은 지역을 중복 선택할 수 없습니다.")
        if not settings.GEMINI_API_KEY or not settings.GEMINI_FILE_SEARCH_STORE_NAME:
            raise GeminiSummaryError("Gemini RAG 설정이 완료되지 않았습니다.")

        payload = self._build_payload(db=db, region_codes=region_codes)
        task_type = "single_summary" if len(region_codes) == 1 else "comparison_summary"
        prompt = (
            "업로드된 Noroon 지역 요약 규칙을 반드시 따른다. "
            "입력 JSON의 데이터 외 사실을 만들지 말고, 교통 데이터 없음은 언급하지 않는다. "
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
        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        for attempt in range(self.MAX_RETRY_COUNT):
            try:
                response = client.models.generate_content(
                    model=settings.GEMINI_MODEL,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        tools=[
                            types.Tool(
                                file_search=types.FileSearch(
                                    file_search_store_names=[settings.GEMINI_FILE_SEARCH_STORE_NAME]
                                )
                            )
                        ],
                        response_mime_type="application/json",
                        response_schema=GeminiSummaryOutput,
                        temperature=0.2,
                    ),
                )
                return GeminiSummaryOutput.model_validate_json(response.text)
            except Exception as exc:
                is_rate_limited = "RESOURCE_EXHAUSTED" in str(exc)
                if not is_rate_limited or attempt == self.MAX_RETRY_COUNT - 1:
                    raise GeminiSummaryError("Gemini 요약 생성에 실패했습니다.") from exc
                time.sleep(2 ** (attempt + 1))

        raise GeminiSummaryError("Gemini 요약 생성에 실패했습니다.")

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
                    "traffic": {"available": False, "message": "데이터가 없습니다."},
                }
                for code in region_codes
            ],
        }

    @staticmethod
    def _number(value: Decimal | int | float) -> float:
        return float(value)
