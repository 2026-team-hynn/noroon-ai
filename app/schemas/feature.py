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