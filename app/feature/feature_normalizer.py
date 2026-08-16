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
        MetricKey.BUS_MORNING_PASSENGER,
        MetricKey.BUS_EVENING_PASSENGER,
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

        Higher-is-better:
            (value - min) / (max - min) * 100

        Lower-is-better:
            (max - value) / (max - min) * 100

        If all values are identical:
            return 50.
        """

        if value is None:
            return Decimal("0.00")

        if min_value is None or max_value is None:
            return Decimal("0.00")

        if max_value == min_value:
            return Decimal("50.00")

        score = (
            (value - min_value)
            / (max_value - min_value)
        ) * Decimal("100")

        if metric_key in self.REVERSE_METRICS:
            score = Decimal("100") - score

        if score < Decimal("0"):
            score = Decimal("0")

        if score > Decimal("100"):
            score = Decimal("100")

        return score.quantize(
            Decimal("0.01")
        )