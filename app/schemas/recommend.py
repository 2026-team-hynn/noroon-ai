from pydantic import BaseModel, Field


class RecommendWeights(BaseModel):
    housing: float = Field(default=0)
    noise: float = Field(default=0)
    safety: float = Field(default=0)
    convenience: float = Field(default=0)
    traffic: float = Field(default=0)
    population: float = Field(default=0)


class RecommendRequest(BaseModel):
    region_code: str
    weights: RecommendWeights


class TopRegionItem(BaseModel):
    region_code: str
    region_name: str
    admin_code: str
    admin_name: str
    weighted_score: float


class CategoryScores(BaseModel):
    housing: float
    noise: float
    safety: float
    convenience: float
    traffic: float
    population: float


class RecommendResponse(BaseModel):
    top_regions: list[TopRegionItem]
    category_scores: CategoryScores
    top_features: list[str]
    similar_regions: list[str]
