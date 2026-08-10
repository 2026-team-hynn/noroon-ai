from pydantic import BaseModel


class FeatureResponse(BaseModel):
    region_code: str
    region_name: str
    data_version: str

    housing_score: float
    noise_score: float
    safety_score: float
    convenience_score: float

    base_score: float