import logging

from sqlalchemy.orm import Session

from app.repositories.similarity_repository import (
    SimilarityRepository,
)
from app.similarity.feature_vector_builder import (
    FeatureVectorBuilder,
)
from app.similarity.similarity_calculator import (
    SimilarityCalculator,
)

logger = logging.getLogger(__name__)

class SimilarityService:
    """
    Region Similarity 계산 및 저장 수행
    """

    def __init__(self) -> None:
        self._feature_vector_builder = FeatureVectorBuilder()
        self._similarity_calculator = SimilarityCalculator()
        self._similarity_repository = SimilarityRepository()

    def calculate(
        self,
        db: Session,
        data_version: str,
    ) -> None:
        """
        Region Similarity 계산 후 저장
        """

        feature_vectors = self._feature_vector_builder.build(
            db=db,
            data_version=data_version,
        )
        if not feature_vectors:
            logger.warning(
                "No feature vectors found. Skip similarity calculation."
            )
            return

        similarities = self._similarity_calculator.calculate(
            feature_vectors=feature_vectors,
        )

        for similarity in similarities:
            self._similarity_repository.upsert_similarity(
                db=db,
                region_code=similarity["region_code"],
                target_region_code=similarity[
                    "target_region_code"
                ],
                similarity_score=similarity[
                    "similarity_score"
                ],
                similarity_version=data_version,
            )

        db.commit()
        
        logger.info(
            "Saved %d region similarities.",
            len(similarities),
        )