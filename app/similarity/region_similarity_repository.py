from sqlalchemy.orm import Session

from app.models.region_similarity import RegionSimilarity


class RegionSimilarityRepository:

    def save_all(
        self,
        db: Session,
        similarities: list[dict[str, float | str]],
        similarity_version: str,
    ) -> None:

        for similarity in similarities:

            exists = (
                db.query(RegionSimilarity)
                .filter(
                    RegionSimilarity.region_code
                    == similarity["region_code"],
                    RegionSimilarity.target_region_code
                    == similarity["target_region_code"],
                    RegionSimilarity.similarity_version
                    == similarity_version,
                )
                .first()
            )

            if exists:
                exists.similarity_score = similarity[
                    "similarity_score"
                ]
                continue

            db.add(
                RegionSimilarity(
                    region_code=similarity["region_code"],
                    target_region_code=similarity[
                        "target_region_code"
                    ],
                    similarity_score=similarity[
                        "similarity_score"
                    ],
                    similarity_version=similarity_version,
                )
            )

        db.commit()