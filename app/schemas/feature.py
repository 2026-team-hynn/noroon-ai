from typing import Literal

from pydantic import BaseModel
from pydantic import Field


# ==================================================
# Feature
# ==================================================

class RegionListItem(BaseModel):
    region_code: str
    region_name: str
    sigungu_code: str
    sigungu_name: str | None


class RegionListResponse(BaseModel):
    regions: list[RegionListItem]


class FeatureResponse(BaseModel):
    region_code: str
    region_name: str
    data_version: str

    noise_score: float
    safety_score: float
    convenience_score: float
    traffic_score: float

    base_score: float


class CategoryScoreDetail(BaseModel):
    region_score: float
    sigungu_average_score: float
    seoul_average_score: float


class RegionDetailScores(BaseModel):
    convenience: CategoryScoreDetail
    safety: CategoryScoreDetail
    noise: CategoryScoreDetail
    traffic: CategoryScoreDetail


class RegionDetailResponse(BaseModel):
    region_code: str
    region_name: str
    sigungu_code: str
    sigungu_name: str | None
    feature_version: str
    scores: RegionDetailScores


# ==================================================
# Score
# ==================================================

class RegionScoreResponse(BaseModel):
    region_code: str
    region_name: str

    feature_version: str
    model_version: str

    noise_score: float
    safety_score: float
    convenience_score: float
    traffic_score: float

    base_score: float


# ==================================================
# Percentile Snapshot
# ==================================================

class MetricPercentileItem(BaseModel):
    category_key: str
    metric_key: str
    display_name: str
    unit: str
    display_value: int | float
    comparison_value: int | float
    direction: str
    rank_order: int
    cohort_size: int
    top_percent: float
    percentile_label: Literal["상위", "하위"]
    display_percent: int
    data_version: str


class CategoryPercentileItem(BaseModel):
    category_key: str
    category_score: float
    rank_order: int
    cohort_size: int
    top_percent: float
    percentile_label: Literal["상위", "하위"]
    display_percent: int
    feature_version: str


class TrafficAvailability(BaseModel):
    available: bool
    message: str


class RegionPercentileResponse(BaseModel):
    region_code: str
    region_name: str
    calculation_version: str
    metrics: list[MetricPercentileItem]
    categories: list[CategoryPercentileItem]
    traffic: TrafficAvailability


# ==================================================
# Gemini Region Summary
# ==================================================

class RegionSummaryRequest(BaseModel):
    region_codes: list[str] = Field(min_length=1, max_length=3)
    contract_type: Literal["jeonse", "monthly"] | None = None


class RegionSummaryResponse(BaseModel):
    summary_type: Literal["single", "comparison"]
    summary: str
    mentioned_metrics: list[str]
    data_warning: bool


class RegionComparisonSummaryRequest(BaseModel):
    region_codes: list[str] = Field(min_length=2, max_length=3)


class RegionComparisonSummaryResponse(BaseModel):
    summary_type: Literal["comparison"] = "comparison"
    region_codes: list[str]
    summary_version: str
    data_version: str
    summary: str
    mentioned_metrics: list[str]
    data_warning: bool


AnalysisCategory = Literal[
    "noise",
    "safety",
    "convenience",
    "traffic",
    "demographics",
]


class RegionCategorySummaryRequest(BaseModel):
    categories: list[AnalysisCategory] | None = None


LegacyAnalysisCategory = Literal[
    "convenience", "safety", "noise", "population", "traffic"
]


class LegacyRegionCategorySummaryRequest(BaseModel):
    region_code: str
    categories: list[LegacyAnalysisCategory] | None = None


class LegacyRegionCategorySummaryItem(BaseModel):
    category_key: LegacyAnalysisCategory
    title: str
    available: bool
    summary: str
    mentioned_metrics: list[str]
    data_warning: bool


class LegacyRegionCategorySummaryResponse(BaseModel):
    region_code: str
    region_name: str
    data_version: str
    summaries: list[LegacyRegionCategorySummaryItem]


class RegionCategorySummaryItem(BaseModel):
    summary: str
    mentioned_metrics: list[str]
    data_warning: bool


class RegionCategorySummaryResponse(BaseModel):
    region_code: str
    region_name: str
    summary_version: str
    data_version: str
    summaries: dict[AnalysisCategory, RegionCategorySummaryItem]
    data_warning: bool


class RegionAnalysisSummaryExportItem(BaseModel):
    region_code: str
    region_name: str
    summaries: dict[AnalysisCategory, RegionCategorySummaryItem]
    data_warning: bool


class RegionAnalysisSummaryExportResponse(BaseModel):
    summary_version: str
    data_version: str
    total_count: int
    regions: list[RegionAnalysisSummaryExportItem]


# ==================================================
# Housing Visualization
# ==================================================

class HousingVisualizationMetric(BaseModel):
    count: int
    value: int | float | None


class HousingVisualizationHousing(BaseModel):
    officetel: HousingVisualizationMetric
    rowhouse: HousingVisualizationMetric
    apartment: HousingVisualizationMetric


class HousingVisualizationSeoulAverage(BaseModel):
    officetel: int | float | None
    rowhouse: int | float | None
    apartment: int | float | None


class HousingVisualizationResponse(BaseModel):
    region_code: str
    region_name: str
    contract_type: Literal["jeonse", "monthly"]

    data_period_start: str
    data_period_end: str

    housing: HousingVisualizationHousing

    seoul_average: HousingVisualizationSeoulAverage


# ==================================================
# Population Visualization
# ==================================================

class PopulationVisualizationResponse(BaseModel):
    region_code: str
    region_name: str
    data_version: str

    total: float
    domestic: float
    foreign: float
    domestic_ratio: float
    foreign_ratio: float


# ==================================================
# Region Recommendations
# ==================================================

class RegionRecommendationItem(BaseModel):
    region_code: str
    region_name: str
    rank: int
    base_score: float
    comparison_value: int | float | None
    difference: int | float | None


class RegionRecommendationGroups(BaseModel):
    score: list[RegionRecommendationItem]
    housing: list[RegionRecommendationItem]
    traffic: list[RegionRecommendationItem]


class RegionRecommendationResponse(BaseModel):
    region_code: str
    region_name: str
    contract_type: Literal["jeonse", "monthly"]
    feature_version: str
    recommendations: RegionRecommendationGroups


# ==================================================
# Region Comparison
# ==================================================

class ScoreComparisonItem(BaseModel):
    noise_score: float
    safety_score: float
    convenience_score: float
    traffic_score: float
    base_score: float


class RegionComparisonResponse(BaseModel):
    region_code: str
    region_name: str

    sigungu_code: str
    sigungu_name: str | None

    feature_version: str

    region: ScoreComparisonItem
    sigungu_average: ScoreComparisonItem
    seoul_average: ScoreComparisonItem


# ==================================================
# Similar Region
# ==================================================

class SimilarRegionItem(BaseModel):
    region_code: str
    region_name: str

    sigungu_code: str
    sigungu_name: str | None

    rank: int
    similarity_score: float


class SimilarRegionResponse(BaseModel):
    region_code: str
    region_name: str

    contract_type: Literal["jeonse", "monthly"]
    feature_version: str
    model_version: str
    housing_metric_applied: bool
    data_warning: bool

    similar_regions: list[SimilarRegionItem]
