import math


class SimilarityCalculator:
    """카테고리 그룹별 차이를 같은 비중으로 반영한다."""

    def calculate(
        self,
        source_vector: dict[str, list[float]],
        target_vector: dict[str, list[float]],
    ) -> float:
        if source_vector.keys() != target_vector.keys():
            raise ValueError("Feature vector groups do not match")
        if not source_vector:
            return 0.0

        group_squared_distances = []
        for group_name, source_values in source_vector.items():
            target_values = target_vector[group_name]
            if len(source_values) != len(target_values):
                raise ValueError(
                    f"Feature vector dimensions do not match: {group_name}"
                )
            if not source_values:
                raise ValueError(f"Feature vector group is empty: {group_name}")
            group_squared_distances.append(
                sum(
                    (source - target) ** 2
                    for source, target in zip(source_values, target_values)
                )
                / len(source_values)
            )

        distance = math.sqrt(
            sum(group_squared_distances) / len(group_squared_distances)
        )
        return max(0.0, min(1.0, 1.0 - distance))
