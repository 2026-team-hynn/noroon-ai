from sqlalchemy.orm import Session

from app.batch.similarity.feature_vector_builder import (
    FeatureVectorBuilder,
)
from app.batch.similarity.similarity_calculator import (
    SimilarityCalculator,
)
from app.models.region_similarity import RegionSimilarity
from app.repositories.similarity_repository import (
    SimilarityRepository,
)


class SimilarityService:

    def __init__(self):
        self.vector_builder = (
            FeatureVectorBuilder()
        )

        self.calculator = (
            SimilarityCalculator()
        )

        self.repository = (
            SimilarityRepository()
        )

    def build(
        self,
        db: Session,
        feature_version: str,
        housing_data_version: str,
        population_data_version: str,
        model_version: str,
        top_n: int,
    ) -> int:

        vectors = (
            self.vector_builder.build_all(
                db=db,
                feature_version=feature_version,
                housing_data_version=(
                    housing_data_version
                ),
                population_data_version=(
                    population_data_version
                ),
            )
        )

        (
            db.query(RegionSimilarity)
            .filter(
                RegionSimilarity.feature_version
                == feature_version,
                RegionSimilarity.model_version
                == model_version,
            )
            .delete(synchronize_session=False)
        )

        saved_count = 0

        for (
            region_code,
            source_vector,
        ) in vectors.items():

            similarity_results = []

            for (
                target_region_code,
                target_vector,
            ) in vectors.items():

                if (
                    region_code
                    == target_region_code
                ):
                    continue

                similarity_score = (
                    self.calculator.calculate(
                        source_vector=source_vector,
                        target_vector=target_vector,
                    )
                )

                similarity_results.append(
                    {
                        "similar_region_code": (
                            target_region_code
                        ),
                        "similarity_score": (
                            similarity_score
                        ),
                    }
                )

            similarity_results.sort(
                key=lambda item: (
                    item["similarity_score"]
                ),
                reverse=True,
            )

            top_results = (
                similarity_results[:top_n]
            )

            for (
                index,
                item,
            ) in enumerate(
                top_results,
                start=1,
            ):

                self.repository.upsert(
                    db=db,
                    region_code=region_code,
                    similar_region_code=(
                        item[
                            "similar_region_code"
                        ]
                    ),
                    rank_order=index,
                    similarity_score=(
                        item[
                            "similarity_score"
                        ]
                    ),
                    feature_version=feature_version,
                    model_version=model_version,
                )

                saved_count += 1

        db.commit()

        return saved_count