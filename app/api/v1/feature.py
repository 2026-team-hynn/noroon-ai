from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.region import Region
from app.models.region_feature import RegionFeature
from app.schemas.feature import FeatureResponse
from app.schemas.feature import HousingVisualizationResponse
from app.services.housing_visualization_builder import (
    HousingVisualizationBuilder,
)


router = APIRouter(
    prefix="/regions",
    tags=["feature"],
)


@router.get(
    "/{region_code}/features",
    response_model=FeatureResponse,
)
def get_region_features(
    region_code: str,
    db: Session = Depends(get_db),
):
    region = (
        db.query(Region)
        .filter(
            Region.region_code == region_code,
        )
        .first()
    )

    if region is None:
        raise HTTPException(
            status_code=404,
            detail={
                "error": {
                    "code": "REGION_NOT_FOUND",
                    "message": "해당 법정동을 찾을 수 없습니다.",
                }
            },
        )

    feature = (
        db.query(RegionFeature)
        .filter(
            RegionFeature.region_code
            == region_code,
        )
        .order_by(
            RegionFeature.feature_version.desc(),
        )
        .first()
    )

    if feature is None:
        raise HTTPException(
            status_code=404,
            detail={
                "error": {
                    "code": "FEATURE_NOT_FOUND",
                    "message": "해당 지역의 Feature를 찾을 수 없습니다.",
                }
            },
        )

    return FeatureResponse(
        region_code=region.region_code,
        region_name=region.region_name,
        data_version=feature.feature_version,
        noise_score=feature.noise_score,
        safety_score=feature.safety_score,
        commercial_score=feature.commercial_score,
        living_score=feature.living_score,
        base_score=feature.base_score,
    )


@router.get(
    "/{region_code}/housing/visualization",
    response_model=HousingVisualizationResponse,
)
def get_housing_visualization(
    region_code: str,
    db: Session = Depends(get_db),
):
    region = (
        db.query(Region)
        .filter(
            Region.region_code == region_code,
        )
        .first()
    )

    if region is None:
        raise HTTPException(
            status_code=404,
            detail={
                "error": {
                    "code": "REGION_NOT_FOUND",
                    "message": "해당 법정동을 찾을 수 없습니다.",
                }
            },
        )

    result = (
        HousingVisualizationBuilder.build(
            db=db,
            region_code=region_code,
        )
    )

    return HousingVisualizationResponse(
        region_code=region.region_code,
        region_name=region.region_name,
        data_period_start="2024-08",
        data_period_end="2025-07",
        housing=result["region"],
        seoul_average={
            "officetel": result["seoul"]["officetel"]["average"],
            "rowhouse": result["seoul"]["rowhouse"]["average"],
            "apartment": result["seoul"]["apartment"]["average"],
        },
    )