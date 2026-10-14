from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Query
from typing import Literal
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.repositories.similarity_repository import (
    SimilarityRepository,
)
from app.models.region_score_snapshot import (
    RegionScoreSnapshot,
)

from app.core.database import get_db
from app.core.config import settings
from app.core.constants.metric import MetricKey
from app.models.cleaned_dataset_value import CleanedDatasetValue
from app.models.region import Region
from app.models.region_feature import RegionFeature
from app.models.region_category_percentile_snapshot import (
    RegionCategoryPercentileSnapshot,
)
from app.models.region_metric_percentile_snapshot import (
    RegionMetricPercentileSnapshot,
)
from app.core.constants.metric_definition import METRIC_DEFINITIONS

from app.schemas.feature import (
    FeatureResponse,
)
from app.schemas.feature import (
    CategoryScoreDetail,
    RegionDetailResponse,
    RegionDetailScores,
)
from app.schemas.feature import (
    RegionListItem,
    RegionListResponse,
)
from app.schemas.feature import (
    HousingVisualizationResponse,
)
from app.schemas.feature import (
    PopulationVisualizationResponse,
)
from app.schemas.feature import (
    RegionRecommendationResponse,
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
from app.services.housing_value_formatter import format_housing_metric_value
from app.services.population_visualization_builder import (
    PopulationVisualizationBuilder,
)
from app.services.region_recommendation_builder import (
    RegionRecommendationBuilder,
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
from app.schemas.feature import (
    CategoryPercentileItem,
    MetricPercentileItem,
    RegionPercentileResponse,
    TrafficAvailability,
)
from app.schemas.feature import (
    RegionComparisonSummaryRequest,
    RegionComparisonSummaryResponse,
    RegionSummaryRequest,
    RegionSummaryResponse,
)
from app.schemas.feature import (
    LegacyRegionCategorySummaryRequest,
    LegacyRegionCategorySummaryResponse,
    RegionAnalysisSummaryExportResponse,
    RegionCategorySummaryRequest,
    RegionCategorySummaryResponse,
)
from app.services.analysis_summary_service import (
    AnalysisSummaryDataError,
    AnalysisSummaryService,
)
from app.services.percentile_service import PercentileService

router = APIRouter(
    prefix="/regions",
    tags=["feature"],
)


@router.post(
    "/ai-summary",
    response_model=RegionSummaryResponse,
    deprecated=True,
)
def create_region_ai_summary(
    request: RegionSummaryRequest,
    db: Session = Depends(get_db),
):
    try:
        service = AnalysisSummaryService()
        if len(request.region_codes) == 1:
            analysis = service.get_region_summaries(
                db=db,
                region_code=request.region_codes[0],
            )
            result = {
                "summary": " ".join(
                    item["summary"] for item in analysis["summaries"].values()
                ),
                "mentioned_metrics": list(
                    dict.fromkeys(
                        metric_key
                        for item in analysis["summaries"].values()
                        for metric_key in item["mentioned_metrics"]
                    )
                ),
                "data_warning": analysis["data_warning"],
            }
        else:
            result = service.build_comparison(
                db=db,
                region_codes=request.region_codes,
            )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except AnalysisSummaryDataError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return RegionSummaryResponse(
        summary_type="single" if len(request.region_codes) == 1 else "comparison",
        summary=result["summary"],
        mentioned_metrics=result["mentioned_metrics"],
        data_warning=result["data_warning"],
    )


@router.post(
    "/ai-summary/categories",
    response_model=LegacyRegionCategorySummaryResponse,
    deprecated=True,
)
def create_region_category_ai_summary(
    request: LegacyRegionCategorySummaryRequest,
    db: Session = Depends(get_db),
):
    requested_categories = request.categories or [
        "convenience",
        "safety",
        "noise",
        "population",
        "traffic",
    ]
    normalized_categories = [
        "demographics" if category == "population" else category
        for category in requested_categories
    ]
    try:
        result = AnalysisSummaryService().get_region_summaries(
            db=db,
            region_code=request.region_code,
            categories=normalized_categories,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except AnalysisSummaryDataError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    titles = {
        "convenience": "생활편의",
        "safety": "안전",
        "noise": "소음",
        "population": "인구",
        "traffic": "교통",
    }
    summaries = []
    for category_key in requested_categories:
        normalized_key = (
            "demographics" if category_key == "population" else category_key
        )
        summary = result["summaries"][normalized_key]
        summaries.append(
            {
                "category_key": category_key,
                "title": titles[category_key],
                "available": True,
                **summary,
            }
        )

    return LegacyRegionCategorySummaryResponse(
        region_code=result["region_code"],
        region_name=result["region_name"],
        data_version=result["data_version"],
        summaries=summaries,
    )


@router.get(
    "/analysis-summaries/export",
    response_model=RegionAnalysisSummaryExportResponse,
)
def export_region_analysis_summaries(
    db: Session = Depends(get_db),
):
    try:
        result = AnalysisSummaryService().export_region_summaries(db=db)
    except AnalysisSummaryDataError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return RegionAnalysisSummaryExportResponse(**result)


@router.post(
    "/{region_code}/analysis-summaries",
    response_model=RegionCategorySummaryResponse,
)
def create_region_analysis_summaries(
    region_code: str,
    request: RegionCategorySummaryRequest,
    db: Session = Depends(get_db),
):
    try:
        result = AnalysisSummaryService().get_region_summaries(
            db=db,
            region_code=region_code,
            categories=request.categories,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except AnalysisSummaryDataError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return RegionCategorySummaryResponse(**result)


@router.post(
    "/comparison-summary",
    response_model=RegionComparisonSummaryResponse,
)
def create_region_comparison_summary(
    request: RegionComparisonSummaryRequest,
    db: Session = Depends(get_db),
):
    try:
        result = AnalysisSummaryService().build_comparison(
            db=db,
            region_codes=request.region_codes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except AnalysisSummaryDataError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return RegionComparisonSummaryResponse(**result)


# ==================================================
# Feature
# ==================================================


@router.get(
    "",
    response_model=RegionListResponse,
)
def get_regions(
    db: Session = Depends(get_db),
):
    regions = (
        db.query(Region)
        .filter(
            Region.sido_code == "11",
            Region.region_code.in_(db.query(RegionFeature.region_code).distinct()),
        )
        .order_by(Region.sigungu_code.asc(), Region.region_name.asc())
        .all()
    )

    return RegionListResponse(
        regions=[
            RegionListItem(
                region_code=region.region_code,
                region_name=region.region_name,
                sigungu_code=region.sigungu_code,
                sigungu_name=region.sigungu_name,
            )
            for region in regions
        ]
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
            RegionFeature.region_code == region_code,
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
        traffic_score=feature.traffic_score,
        base_score=feature.base_score,
    )


# ==================================================
# Region Detail Score Comparison
# ==================================================


@router.get(
    "/{region_code}/detail",
    response_model=RegionDetailResponse,
)
def get_region_detail(
    region_code: str,
    db: Session = Depends(get_db),
):
    region = (
        db.query(Region)
        .filter(Region.region_code == region_code)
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
        .filter(RegionFeature.region_code == region_code)
        .order_by(RegionFeature.feature_version.desc())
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

    score_columns = {
        "convenience": RegionFeature.convenience_score,
        "safety": RegionFeature.safety_score,
        "noise": RegionFeature.noise_score,
        "traffic": RegionFeature.traffic_score,
    }
    average_columns = [
        func.avg(column).label(category_key)
        for category_key, column in score_columns.items()
    ]
    sigungu_average = (
        db.query(*average_columns)
        .join(Region, Region.region_code == RegionFeature.region_code)
        .filter(
            Region.sigungu_code == region.sigungu_code,
            RegionFeature.feature_version == feature.feature_version,
        )
        .one()
    )
    seoul_average = (
        db.query(*average_columns)
        .join(Region, Region.region_code == RegionFeature.region_code)
        .filter(
            Region.sido_code == "11",
            RegionFeature.feature_version == feature.feature_version,
        )
        .one()
    )

    scores = {}
    for category_key in score_columns:
        scores[category_key] = CategoryScoreDetail(
            region_score=round(
                float(getattr(feature, f"{category_key}_score")),
                2,
            ),
            sigungu_average_score=round(
                float(getattr(sigungu_average, category_key)),
                2,
            ),
            seoul_average_score=round(
                float(getattr(seoul_average, category_key)),
                2,
            ),
        )

    return RegionDetailResponse(
        region_code=region.region_code,
        region_name=region.region_name,
        sigungu_code=region.sigungu_code,
        sigungu_name=region.sigungu_name,
        feature_version=feature.feature_version,
        scores=RegionDetailScores(**scores),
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
            RegionScoreSnapshot.region_code == region_code,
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
        traffic_score=snapshot.traffic_score,
        base_score=snapshot.base_score,
    )


# ==================================================
# Region Percentiles
# ==================================================


@router.get(
    "/{region_code}/percentiles",
    response_model=RegionPercentileResponse,
)
def get_region_percentiles(
    region_code: str,
    db: Session = Depends(get_db),
):
    region = db.query(Region).filter(Region.region_code == region_code).first()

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

    calculation_version = (
        db.query(func.max(RegionMetricPercentileSnapshot.calculation_version))
        .filter(RegionMetricPercentileSnapshot.region_code == region_code)
        .scalar()
    )

    if calculation_version is None:
        raise HTTPException(
            status_code=404,
            detail={
                "error": {
                    "code": "PERCENTILE_NOT_FOUND",
                    "message": "해당 지역의 백분위 데이터가 없습니다.",
                }
            },
        )

    metric_rows = (
        db.query(RegionMetricPercentileSnapshot)
        .filter(
            RegionMetricPercentileSnapshot.region_code == region_code,
            RegionMetricPercentileSnapshot.calculation_version == calculation_version,
        )
        .all()
    )
    category_rows = (
        db.query(RegionCategoryPercentileSnapshot)
        .filter(
            RegionCategoryPercentileSnapshot.region_code == region_code,
            RegionCategoryPercentileSnapshot.calculation_version == calculation_version,
        )
        .all()
    )
    definitions = {
        definition.metric_key: definition for definition in METRIC_DEFINITIONS
    }

    metrics = []
    for row in metric_rows:
        definition = definitions.get(row.metric_key)
        if definition is None:
            continue
        percentile_label, display_percent = (
            PercentileService.build_display_percentile(
                rank_order=row.rank_order,
                cohort_size=row.cohort_size,
                top_percent=row.top_percent,
            )
        )
        metrics.append(
            MetricPercentileItem(
                category_key=row.category_key,
                metric_key=row.metric_key,
                display_name=definition.display_name,
                unit=definition.unit,
                display_value=format_housing_metric_value(
                    row.metric_key,
                    row.display_value,
                ),
                comparison_value=format_housing_metric_value(
                    row.metric_key,
                    row.comparison_value,
                ),
                direction=row.direction,
                rank_order=row.rank_order,
                cohort_size=row.cohort_size,
                top_percent=row.top_percent,
                percentile_label=percentile_label,
                display_percent=display_percent,
                data_version=row.data_version,
            )
        )

    metric_order = {
        definition.metric_key: index
        for index, definition in enumerate(METRIC_DEFINITIONS)
    }
    metrics.sort(key=lambda item: metric_order.get(item.metric_key, 999))

    categories = []
    for row in category_rows:
        percentile_label, display_percent = (
            PercentileService.build_display_percentile(
                rank_order=row.rank_order,
                cohort_size=row.cohort_size,
                top_percent=row.top_percent,
            )
        )
        categories.append(
            CategoryPercentileItem(
                category_key=row.category_key,
                category_score=row.category_score,
                rank_order=row.rank_order,
                cohort_size=row.cohort_size,
                top_percent=row.top_percent,
                percentile_label=percentile_label,
                display_percent=display_percent,
                feature_version=row.feature_version,
            )
        )
    category_order = {
        "convenience": 0,
        "safety": 1,
        "noise": 2,
        "traffic": 3,
    }
    categories.sort(
        key=lambda item: category_order.get(
            item.category_key,
            999,
        )
    )

    return RegionPercentileResponse(
        region_code=region.region_code,
        region_name=region.region_name,
        calculation_version=calculation_version,
        metrics=metrics,
        categories=categories,
        traffic=TrafficAvailability(
            available=True,
            message=(
                "출퇴근 시간대 버스 이용 밀도와 지하철 접근성 데이터를 "
                "제공합니다."
            ),
        ),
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
            RegionFeature.region_code == region_code,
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

    feature_version = feature.feature_version

    # ==================================================
    # Sigungu Average
    # ==================================================

    sigungu_average = (
        db.query(
            func.avg(RegionFeature.noise_score).label("noise_score"),
            func.avg(RegionFeature.safety_score).label("safety_score"),
            func.avg(RegionFeature.convenience_score).label("convenience_score"),
            func.avg(RegionFeature.traffic_score).label("traffic_score"),
            func.avg(RegionFeature.base_score).label("base_score"),
        )
        .join(
            Region,
            Region.region_code == RegionFeature.region_code,
        )
        .filter(
            Region.sigungu_code == region.sigungu_code,
            RegionFeature.feature_version == feature_version,
        )
        .one()
    )

    # ==================================================
    # Seoul Average
    # ==================================================

    seoul_average = (
        db.query(
            func.avg(RegionFeature.noise_score).label("noise_score"),
            func.avg(RegionFeature.safety_score).label("safety_score"),
            func.avg(RegionFeature.convenience_score).label("convenience_score"),
            func.avg(RegionFeature.traffic_score).label("traffic_score"),
            func.avg(RegionFeature.base_score).label("base_score"),
        )
        .filter(
            RegionFeature.feature_version == feature_version,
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
            traffic_score=feature.traffic_score,
            base_score=feature.base_score,
        ),
        sigungu_average=ScoreComparisonItem(
            noise_score=sigungu_average.noise_score,
            safety_score=sigungu_average.safety_score,
            convenience_score=(sigungu_average.convenience_score),
            traffic_score=(sigungu_average.traffic_score),
            base_score=sigungu_average.base_score,
        ),
        seoul_average=ScoreComparisonItem(
            noise_score=seoul_average.noise_score,
            safety_score=seoul_average.safety_score,
            convenience_score=(seoul_average.convenience_score),
            traffic_score=(seoul_average.traffic_score),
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
    contract_type: Literal["jeonse", "monthly"] = Query(...),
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

    similarity_repository = SimilarityRepository()

    # 현재 최신 Feature Version 조회
    feature = (
        db.query(RegionFeature)
        .filter(
            RegionFeature.region_code == region_code,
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

    feature_version = feature.feature_version

    model_version = settings.SIMILARITY_MODEL_VERSION

    rows = similarity_repository.get_similar_regions(
        db=db,
        region_code=region_code,
        feature_version=feature_version,
        model_version=model_version,
        contract_type=contract_type,
    )

    if not rows:
        raise HTTPException(
            status_code=404,
            detail={
                "error": {
                    "code": "SIMILARITY_NOT_FOUND",
                    "message": ("해당 지역의 유사도 데이터를 찾을 수 없습니다."),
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
                region_code=(similarity.similar_region_code),
                region_name=(similar_region_name),
                sigungu_code=sigungu_code,
                sigungu_name=sigungu_name,
                rank=similarity.rank_order,
                similarity_score=(similarity.similarity_score),
            )
        )

    housing_metric_key = (
        MetricKey.HOUSING_JEONSE_DEPOSIT
        if contract_type == "jeonse"
        else MetricKey.HOUSING_MONTHLY_RENT
    )
    housing_metric_applied = (
        db.query(CleanedDatasetValue.id)
        .filter(
            CleanedDatasetValue.region_code == region_code,
            CleanedDatasetValue.metric_key == housing_metric_key,
            CleanedDatasetValue.data_version == settings.DATA_VERSION,
        )
        .first()
        is not None
    )

    return SimilarRegionResponse(
        region_code=region.region_code,
        region_name=region.region_name,
        contract_type=contract_type,
        feature_version=feature_version,
        model_version=model_version,
        housing_metric_applied=housing_metric_applied,
        data_warning=not housing_metric_applied,
        similar_regions=similar_regions,
    )


# ==================================================
# Region Recommendations
# ==================================================


@router.get(
    "/{region_code}/recommendations",
    response_model=RegionRecommendationResponse,
)
def get_region_recommendations(
    region_code: str,
    contract_type: Literal["jeonse", "monthly"] = Query(...),
    db: Session = Depends(get_db),
):
    region = db.query(Region).filter(Region.region_code == region_code).first()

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
        .filter(RegionFeature.region_code == region_code)
        .order_by(RegionFeature.feature_version.desc())
        .first()
    )

    if feature is None:
        raise HTTPException(
            status_code=404,
            detail={
                "error": {
                    "code": "FEATURE_NOT_FOUND",
                    "message": "해당 지역의 노른점수를 찾을 수 없습니다.",
                }
            },
        )

    return RegionRecommendationResponse(
        region_code=region.region_code,
        region_name=region.region_name,
        contract_type=contract_type,
        feature_version=feature.feature_version,
        recommendations=RegionRecommendationBuilder.build(
            db=db,
            region_code=region_code,
            feature_version=feature.feature_version,
            contract_type=contract_type,
        ),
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
    contract_type: Literal["jeonse", "monthly"] = Query(...),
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

    result = HousingVisualizationBuilder.build(
        db=db,
        region_code=region_code,
        contract_type=contract_type,
    )

    return HousingVisualizationResponse(
        region_code=region.region_code,
        region_name=region.region_name,
        contract_type=contract_type,
        data_period_start=(
            f"{HousingVisualizationBuilder.DEAL_YMDS[0][:4]}-"
            f"{HousingVisualizationBuilder.DEAL_YMDS[0][4:]}"
        ),
        data_period_end=(
            f"{HousingVisualizationBuilder.DEAL_YMDS[-1][:4]}-"
            f"{HousingVisualizationBuilder.DEAL_YMDS[-1][4:]}"
        ),
        housing=result["region"],
        seoul_average={
            "officetel": (result["seoul"]["officetel"]["average"]),
            "rowhouse": (result["seoul"]["rowhouse"]["average"]),
            "apartment": (result["seoul"]["apartment"]["average"]),
        },
    )


# ==================================================
# Population Visualization
# ==================================================


@router.get(
    "/{region_code}/population/visualization",
    response_model=PopulationVisualizationResponse,
)
def get_population_visualization(
    region_code: str,
    db: Session = Depends(get_db),
):
    region = db.query(Region).filter(Region.region_code == region_code).first()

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

    result = PopulationVisualizationBuilder.build(
        db=db,
        region_code=region_code,
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail={
                "error": {
                    "code": "POPULATION_DATA_NOT_FOUND",
                    "message": "내·외국인 인구 데이터가 아직 준비되지 않았습니다.",
                }
            },
        )

    return PopulationVisualizationResponse(
        region_code=region.region_code,
        region_name=region.region_name,
        **result,
    )
