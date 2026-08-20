import math


class SimilarityCalculator:
    """
    두 지역의 Feature Vector를 비교하여
    Cosine Similarity를 계산한다.

    반환값:
        0.0 ~ 1.0

    계산식:

        A · B
    ----------------
    |A| × |B|
    """

    def calculate(
        self,
        source_vector: list[float],
        target_vector: list[float],
    ) -> float:

        if len(source_vector) != len(target_vector):
            raise ValueError(
                "Feature vector dimensions do not match"
            )

        if not source_vector:
            return 0.0

        dot_product = sum(
            source * target
            for source, target in zip(
                source_vector,
                target_vector,
            )
        )

        source_magnitude = math.sqrt(
            sum(
                value ** 2
                for value in source_vector
            )
        )

        target_magnitude = math.sqrt(
            sum(
                value ** 2
                for value in target_vector
            )
        )

        if source_magnitude == 0:
            return 0.0

        if target_magnitude == 0:
            return 0.0

        similarity = (
            dot_product
            / (
                source_magnitude
                * target_magnitude
            )
        )

        return max(
            0.0,
            min(
                similarity,
                1.0,
            ),
        )