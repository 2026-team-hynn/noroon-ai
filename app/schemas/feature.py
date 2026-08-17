from pydantic import BaseModel


class FeatureResponse(BaseModel):
    region_code: str
    region_name: str
    data_version: str

    noise_score: float
    safety_score: float
    commercial_score: float
    living_score: float

    base_score: float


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