from decimal import Decimal
import math

from app.core.constants.metric import MetricKey


class FeatureNormalizer:
    PRE_SCORED_METRICS = {
        MetricKey.SUBWAY_ACCESSIBILITY_SCORE,
    }
    REVERSE_METRICS = {
        MetricKey.NOISE_COMPLAINT_COUNT_PER_AREA,
        MetricKey.NOISE_CONSTRUCTION_SITE_COUNT_PER_AREA,
        MetricKey.FLOOD_EVENT_COUNT_PER_AREA,
        MetricKey.COMMUTE_BUS_PASSENGER_DENSITY,
    }

    LOG_METRICS = {
        MetricKey.RESTAURANT_COUNT_PER_AREA,
        MetricKey.CONVENIENCE_FACILITY_COUNT_PER_AREA,
        MetricKey.MEDICAL_FACILITY_COUNT_PER_AREA,
        MetricKey.EDUCATION_LEISURE_FACILITY_COUNT_PER_AREA,
        MetricKey.CCTV_COUNT_PER_AREA,
        MetricKey.NOISE_COMPLAINT_COUNT_PER_AREA,
        MetricKey.NOISE_CONSTRUCTION_SITE_COUNT_PER_AREA,
        MetricKey.FLOOD_EVENT_COUNT_PER_AREA,
        MetricKey.COMMUTE_BUS_PASSENGER_DENSITY,
    }

    def normalize(
        self,
        metric_key: MetricKey,
        value: Decimal,
        min_value: Decimal,
        max_value: Decimal,
    ) -> Decimal:
        """
        Normalize metric value to a score between 0 and 100.

        - General metrics:
            Min-Max normalization
        - Reverse metrics:
            Inverse Min-Max normalization
        - Commercial per-area metrics:
            log1p transformation followed by Min-Max normalization
        """

        if metric_key in self.PRE_SCORED_METRICS:
            return max(
                Decimal("0"),
                min(Decimal("100"), value),
            ).quantize(Decimal("0.01"))

        if max_value == min_value:
            return Decimal("0.00")

        if metric_key in self.LOG_METRICS:
            value_float = math.log1p(
                float(value)
            )

            min_float = math.log1p(
                float(min_value)
            )

            max_float = math.log1p(
                float(max_value)
            )

            score = (
                (value_float - min_float)
                / (max_float - min_float)
            )

        else:
            score = (
                (value - min_value)
                / (max_value - min_value)
            )

        if metric_key in self.REVERSE_METRICS:
            score = 1 - score

        score = (
            Decimal(str(score))
            * Decimal("100")
        )

        return score.quantize(
            Decimal("0.01")
        )
