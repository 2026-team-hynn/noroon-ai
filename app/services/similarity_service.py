from sqlalchemy.orm import Session

from app.batch.similarity.feature_vector_builder import (
    FeatureVectorBuilder,
)
from app.batch.similarity.similarity_calculator import (
    SimilarityCalculator,
)
from app.repositories.similarity_repository import (
    SimilarityRepository,
)


class SimilarityService:
    def __init__(self):
        self.vector_builder = FeatureVectorBuilder()

        self.calculator = SimilarityCalculator()

        self.repository = SimilarityRepository()

    def build(
        self,
        db: Session,
        feature_version: str,
        housing_data_version: str,
        population_data_version: str,
        model_version: str,
        contract_type: str,
        top_n: int,
    ) -> int:
        common_vectors, housing_values = self.vector_builder.build_all(
            db=db,
            feature_version=feature_version,
            housing_data_version=(housing_data_version),
            population_data_version=(population_data_version),
            contract_type=contract_type,
        )

        self.repository.delete_version(
            db=db,
            feature_version=feature_version,
            model_version=model_version,
            contract_type=contract_type,
        )
        db.flush()

        saved_count = 0

        for (
            region_code,
            source_vector,
        ) in common_vectors.items():
            similarity_results = []
            source_housing = housing_values.get(region_code)
            housing_metric_applied = source_housing is not None

            for (
                target_region_code,
                target_vector,
            ) in common_vectors.items():
                if region_code == target_region_code:
                    continue

                if housing_metric_applied:
                    target_housing = housing_values.get(target_region_code)
                    if target_housing is None:
                        continue
                    compared_source_vector = {
                        **source_vector,
                        "housing": [source_housing],
                    }
                    compared_target_vector = {
                        **target_vector,
                        "housing": [target_housing],
                    }
                else:
                    compared_source_vector = source_vector
                    compared_target_vector = target_vector

                similarity_score = self.calculator.calculate(
                    source_vector=compared_source_vector,
                    target_vector=compared_target_vector,
                )

                similarity_results.append(
                    {
                        "similar_region_code": (target_region_code),
                        "similarity_score": (similarity_score),
                    }
                )

            similarity_results.sort(
                key=lambda item: (
                    -item["similarity_score"],
                    item["similar_region_code"],
                )
            )

            top_results = similarity_results[:top_n]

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
                    similar_region_code=(item["similar_region_code"]),
                    rank_order=index,
                    similarity_score=(item["similarity_score"]),
                    feature_version=feature_version,
                    model_version=model_version,
                    contract_type=contract_type,
                )

                saved_count += 1

        db.commit()

        return saved_count
