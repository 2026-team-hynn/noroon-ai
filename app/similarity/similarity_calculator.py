from __future__ import annotations

import math
from itertools import combinations


class SimilarityCalculator:
    """
    Region Feature Vector 간 Cosine Similarity를 계산한다.
    """

    @staticmethod
    def calculate(
        feature_vectors: dict[str, list[float]],
    ) -> list[dict[str, float | str]]:
        similarities: list[dict[str, float | str]] = []

        for (
            source_region,
            target_region,
        ) in combinations(feature_vectors.keys(), 2):

            score = SimilarityCalculator._cosine_similarity(
                feature_vectors[source_region],
                feature_vectors[target_region],
            )

            similarities.append(
                {
                    "region_code": source_region,
                    "target_region_code": target_region,
                    "similarity_score": score,
                }
            )

        return similarities

    @staticmethod
    def _cosine_similarity(
        vector_a: list[float],
        vector_b: list[float],
    ) -> float:
        dot_product = sum(
            a * b
            for a, b in zip(vector_a, vector_b)
        )

        norm_a = math.sqrt(
            sum(a * a for a in vector_a)
        )

        norm_b = math.sqrt(
            sum(b * b for b in vector_b)
        )

        if norm_a == 0 or norm_b == 0:
            return 0.0

        return dot_product / (norm_a * norm_b)