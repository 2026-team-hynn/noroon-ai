from typing import Any


class TrafficPipeline:
    """
    서울시 행정동별 버스 승객 데이터를
    출퇴근 시간대 metric으로 변환한다.
    """

    COMMUTE_IN_HOURS = (
        "BUS_PSNG_07",
        "BUS_PSNG_08",
        "BUS_PSNG_09",
        "BUS_PSNG_10",
    )

    COMMUTE_OUT_HOURS = (
        "BUS_PSNG_17",
        "BUS_PSNG_18",
        "BUS_PSNG_19",
        "BUS_PSNG_20",
    )

    @staticmethod
    def calculate_average(
        row: dict[str, Any],
        fields: tuple[str, ...],
    ) -> float:
        values = []

        for field in fields:
            value = row.get(field)

            if value is None:
                continue

            values.append(float(value))

        if not values:
            return 0.0

        return sum(values) / len(values)

    @classmethod
    def calculate_metrics(
        cls,
        row: dict[str, Any],
    ) -> dict[str, float]:
        return {
            "commute_in": cls.calculate_average(
                row,
                cls.COMMUTE_IN_HOURS,
            ),
            "commute_out": cls.calculate_average(
                row,
                cls.COMMUTE_OUT_HOURS,
            ),
        }