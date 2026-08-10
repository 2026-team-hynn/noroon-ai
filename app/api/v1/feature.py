from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.region import Region
from app.models.region_feature import RegionFeature
from app.schemas.feature import FeatureResponse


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
        housing_score=feature.housing_score,
        noise_score=feature.noise_score,
        safety_score=feature.safety_score,
        convenience_score=feature.convenience_score,
        base_score=feature.base_score,
    )