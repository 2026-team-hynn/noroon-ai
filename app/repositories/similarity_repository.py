from sqlalchemy.orm import Session

from app.models.region_similarity import RegionSimilarity


class SimilarityRepository:

    @staticmethod
    def upsert_similarity(
        db: Session,
        region_code: str,
        target_region_code: str,
        similarity_score: float,
        similarity_version: str,
    ) -> None:

        existing = (
            db.query(RegionSimilarity)
            .filter(
                RegionSimilarity.region_code == region_code,
                RegionSimilarity.target_region_code == target_region_code,
                RegionSimilarity.similarity_version == similarity_version,
            )
            .first()
        )

        if existing:
            existing.similarity_score = similarity_score
            return

        db.add(
            RegionSimilarity(
                region_code=region_code,
                target_region_code=target_region_code,
                similarity_score=similarity_score,
                similarity_version=similarity_version,
            )
        )