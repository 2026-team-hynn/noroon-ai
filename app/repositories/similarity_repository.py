from sqlalchemy.orm import Session

from app.models.region import Region
from app.models.region_similarity import (
    RegionSimilarity,
)


class SimilarityRepository:

    def delete_version(
        self,
        db: Session,
        feature_version: str,
        model_version: str,
        contract_type: str,
    ) -> int:
        return (
            db.query(RegionSimilarity)
            .filter(
                RegionSimilarity.feature_version == feature_version,
                RegionSimilarity.model_version == model_version,
                RegionSimilarity.contract_type == contract_type,
            )
            .delete(synchronize_session=False)
        )

    # ==================================================
    # Upsert
    # ==================================================

    def upsert(
        self,
        db: Session,
        region_code: str,
        similar_region_code: str,
        rank_order: int,
        similarity_score: float,
        feature_version: str,
        model_version: str,
        contract_type: str,
    ) -> RegionSimilarity:

        entity = (
            db.query(RegionSimilarity)
            .filter(
                RegionSimilarity.region_code
                == region_code,
                RegionSimilarity.similar_region_code
                == similar_region_code,
                RegionSimilarity.feature_version
                == feature_version,
                RegionSimilarity.model_version
                == model_version,
                RegionSimilarity.contract_type
                == contract_type,
            )
            .first()
        )

        if entity is None:
            entity = RegionSimilarity(
                region_code=region_code,
                similar_region_code=similar_region_code,
                feature_version=feature_version,
                model_version=model_version,
                contract_type=contract_type,
            )

            db.add(entity)

        entity.rank_order = rank_order

        entity.similarity_score = (
            similarity_score
        )

        return entity

    # ==================================================
    # Get Similar Regions
    # ==================================================

    def get_similar_regions(
        self,
        db: Session,
        region_code: str,
        feature_version: str,
        model_version: str,
        contract_type: str,
    ):

        return (
            db.query(
                RegionSimilarity,
                Region.region_name,
                Region.sigungu_code,
                Region.sigungu_name,
            )
            .join(
                Region,
                Region.region_code
                == RegionSimilarity.similar_region_code,
            )
            .filter(
                RegionSimilarity.region_code
                == region_code,
                RegionSimilarity.feature_version
                == feature_version,
                RegionSimilarity.model_version
                == model_version,
                RegionSimilarity.contract_type
                == contract_type,
            )
            .order_by(
                RegionSimilarity.rank_order.asc(),
            )
            .all()
        )
