from pydantic import BaseModel


# ==================================================
# Feature
# ==================================================

class FeatureResponse(BaseModel):
    region_code: str
    region_name: str
    data_version: str

    noise_score: float
    safety_score: float
    convenience_score: float
    education_score: float
    traffic_score: float

    base_score: float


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
    education_score: float
    traffic_score: float

    base_score: float


# ==================================================
# Housing Visualization
# ==================================================

class HousingVisualizationMetric(BaseModel):
    count: int
    value: float | None


class HousingVisualizationHousing(BaseModel):
    officetel: HousingVisualizationMetric
    rowhouse: HousingVisualizationMetric
    apartment: HousingVisualizationMetric


class HousingVisualizationSeoulAverage(BaseModel):
    officetel: float | None
    rowhouse: float | None
    apartment: float | None


class HousingVisualizationResponse(BaseModel):
    region_code: str
    region_name: str

    data_period_start: str
    data_period_end: str

    housing: HousingVisualizationHousing

    seoul_average: HousingVisualizationSeoulAverage


# ==================================================
# Region Comparison
# ==================================================

class ScoreComparisonItem(BaseModel):
    noise_score: float
    safety_score: float
    convenience_score: float
    education_score: float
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

    feature_version: str
    model_version: str

    similar_regions: list[SimilarRegionItem]