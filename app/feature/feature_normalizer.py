from decimal import Decimal

from app.core.constants.metric import MetricKey


class FeatureNormalizer:
    REVERSE_METRICS = {
        MetricKey.OFFICETEL_MODE,
        MetricKey.ROWHOUSE_MODE,
        MetricKey.APARTMENT_MODE,
        MetricKey.NOISE_COMPLAINT_COUNT,
        MetricKey.NOISE_CONSTRUCTION_SITE_COUNT,
        MetricKey.FLOOD_EVENT_COUNT,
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
        """

        if max_value == min_value:
            return Decimal("1")

        score = (
            (value - min_value)
            / (max_value - min_value)
        ) 

        if metric_key in self.REVERSE_METRICS:
            score = Decimal("1")- score

        return score.quantize(Decimal("0.01"))