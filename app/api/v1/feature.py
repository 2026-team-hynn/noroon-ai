from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.repositories.similarity_repository import (
    SimilarityRepository,
)
from app.models.region_score_snapshot import (
    RegionScoreSnapshot,
)

from app.core.database import get_db
from app.models.region import Region
from app.models.region_feature import RegionFeature

from app.schemas.feature import (
    FeatureResponse,
)
from app.schemas.feature import (
    HousingVisualizationResponse,
)
from app.schemas.feature import (
    RegionComparisonResponse,
)
from app.schemas.feature import (
    ScoreComparisonItem,
)

from app.services.housing_visualization_builder import (
    HousingVisualizationBuilder,
)
from app.schemas.feature import (
    SimilarRegionItem,
)
from app.schemas.feature import (
    SimilarRegionResponse,
)
from app.schemas.feature import (
    RegionScoreResponse,
)

router = APIRouter(
    prefix="/regions",
    tags=["feature"],
)


# ==================================================
# Feature
# ==================================================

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
        convenience_score=feature.convenience_score,
        education_score=feature.education_score,
        traffic_score=feature.traffic_score,
        base_score=feature.base_score,
    )

# ==================================================
# Region Scores
# ==================================================

@router.get(
    "/{region_code}/scores",
    response_model=RegionScoreResponse,
)
def get_region_scores(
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

    snapshot = (
        db.query(RegionScoreSnapshot)
        .filter(
            RegionScoreSnapshot.region_code
            == region_code,
        )
        .order_by(
            RegionScoreSnapshot.feature_version.desc(),
            RegionScoreSnapshot.model_version.desc(),
        )
        .first()
    )

    if snapshot is None:
        raise HTTPException(
            status_code=404,
            detail={
                "error": {
                    "code": "SCORE_NOT_FOUND",
                    "message": "해당 지역의 점수 데이터를 찾을 수 없습니다.",
                }
            },
        )

    return RegionScoreResponse(
        region_code=region.region_code,
        region_name=region.region_name,

        feature_version=snapshot.feature_version,
        model_version=snapshot.model_version,

        noise_score=snapshot.noise_score,
        safety_score=snapshot.safety_score,
        convenience_score=snapshot.convenience_score,
        education_score=snapshot.education_score,
        traffic_score=snapshot.traffic_score,

        base_score=snapshot.base_score,
    )
# ==================================================
# Region Comparison
# ==================================================

@router.get(
    "/{region_code}/comparison",
    response_model=RegionComparisonResponse,
)
def get_region_comparison(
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

    feature_version = (
        feature.feature_version
    )

    # ==================================================
    # Sigungu Average
    # ==================================================

    sigungu_average = (
        db.query(
            func.avg(
                RegionFeature.noise_score
            ).label("noise_score"),

            func.avg(
                RegionFeature.safety_score
            ).label("safety_score"),

            func.avg(
                RegionFeature.convenience_score
            ).label("convenience_score"),

            func.avg(
                RegionFeature.education_score
            ).label("education_score"),

            func.avg(
                RegionFeature.traffic_score
            ).label("traffic_score"),

            func.avg(
                RegionFeature.base_score
            ).label("base_score"),
        )
        .join(
            Region,
            Region.region_code
            == RegionFeature.region_code,
        )
        .filter(
            Region.sigungu_code
            == region.sigungu_code,

            RegionFeature.feature_version
            == feature_version,
        )
        .one()
    )

    # ==================================================
    # Seoul Average
    # ==================================================

    seoul_average = (
        db.query(
            func.avg(
                RegionFeature.noise_score
            ).label("noise_score"),

            func.avg(
                RegionFeature.safety_score
            ).label("safety_score"),

            func.avg(
                RegionFeature.convenience_score
            ).label("convenience_score"),

            func.avg(
                RegionFeature.education_score
            ).label("education_score"),

            func.avg(
                RegionFeature.traffic_score
            ).label("traffic_score"),

            func.avg(
                RegionFeature.base_score
            ).label("base_score"),
        )
        .filter(
            RegionFeature.feature_version
            == feature_version,
        )
        .one()
    )

    return RegionComparisonResponse(
        region_code=region.region_code,
        region_name=region.region_name,

        sigungu_code=region.sigungu_code,
        sigungu_name=region.sigungu_name,

        feature_version=feature_version,

        region=ScoreComparisonItem(
            noise_score=feature.noise_score,
            safety_score=feature.safety_score,
            convenience_score=feature.convenience_score,
            education_score=feature.education_score,
            traffic_score=feature.traffic_score,
            base_score=feature.base_score,
        ),

        sigungu_average=ScoreComparisonItem(
            noise_score=sigungu_average.noise_score,
            safety_score=sigungu_average.safety_score,
            convenience_score=(
                sigungu_average.convenience_score
            ),
            education_score=(
                sigungu_average.education_score
            ),
            traffic_score=(
                sigungu_average.traffic_score
            ),
            base_score=sigungu_average.base_score,
        ),

        seoul_average=ScoreComparisonItem(
            noise_score=seoul_average.noise_score,
            safety_score=seoul_average.safety_score,
            convenience_score=(
                seoul_average.convenience_score
            ),
            education_score=(
                seoul_average.education_score
            ),
            traffic_score=(
                seoul_average.traffic_score
            ),
            base_score=seoul_average.base_score,
        ),
    )

# ==================================================
# Similar Regions
# ==================================================

@router.get(
    "/{region_code}/similar",
    response_model=SimilarRegionResponse,
)
def get_similar_regions(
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

    similarity_repository = (
        SimilarityRepository()
    )

    # 현재 최신 Feature Version 조회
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

    feature_version = (
        feature.feature_version
    )

    model_version = "basic-v1"

    rows = (
        similarity_repository.get_similar_regions(
            db=db,
            region_code=region_code,
            feature_version=feature_version,
            model_version=model_version,
        )
    )

    if not rows:
        raise HTTPException(
            status_code=404,
            detail={
                "error": {
                    "code": "SIMILARITY_NOT_FOUND",
                    "message": (
                        "해당 지역의 유사도 데이터를 "
                        "찾을 수 없습니다."
                    ),
                }
            },
        )

    similar_regions = []

    for (
        similarity,
        similar_region_name,
        sigungu_code,
        sigungu_name,
    ) in rows:

        similar_regions.append(
            SimilarRegionItem(
                region_code=(
                    similarity.similar_region_code
                ),
                region_name=(
                    similar_region_name
                ),
                sigungu_code=sigungu_code,
                sigungu_name=sigungu_name,
                rank=similarity.rank_order,
                similarity_score=(
                    similarity.similarity_score
                ),
            )
        )

    return SimilarRegionResponse(
        region_code=region.region_code,
        region_name=region.region_name,
        feature_version=feature_version,
        model_version=model_version,
        similar_regions=similar_regions,
    )

# ==================================================
# Housing Visualization
# ==================================================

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
            "officetel": (
                result["seoul"]["officetel"]["average"]
            ),
            "rowhouse": (
                result["seoul"]["rowhouse"]["average"]
            ),
            "apartment": (
                result["seoul"]["apartment"]["average"]
            ),
        },
    )