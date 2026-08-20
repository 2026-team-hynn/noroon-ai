from decimal import Decimal


class MetricNormalizer:
    """
    유사도 계산에 사용하는 metric 값을
    0~1 범위로 정규화한다.

    처리 기준:
        - 이미 0~100 점수인 Feature Score는 0~1로 변환
        - Population Ratio는 그대로 사용
        - Housing 등 절대값 metric은 Min-Max 정규화
    """

    def normalize_score(
        self,
        value: Decimal | float | int | None,
    ) -> float:

        if value is None:
            return 0.0

        normalized = (
            float(value)
            / 100.0
        )

        return self._clamp(
            normalized
        )

    def normalize_min_max(
        self,
        value: Decimal | float | int | None,
        min_value: Decimal | float | int | None,
        max_value: Decimal | float | int | None,
    ) -> float:

        if value is None:
            return 0.0

        if (
            min_value is None
            or max_value is None
        ):
            return 0.0

        value = float(value)
        min_value = float(min_value)
        max_value = float(max_value)

        if max_value == min_value:
            return 0.0

        normalized = (
            (value - min_value)
            / (max_value - min_value)
        )

        return self._clamp(
            normalized
        )

    def normalize_ratio(
        self,
        value: Decimal | float | int | None,
    ) -> float:

        if value is None:
            return 0.0

        return self._clamp(
            float(value)
        )

    def _clamp(
        self,
        value: float,
    ) -> float:

        return max(
            0.0,
            min(
                value,
                1.0,
            ),
        )