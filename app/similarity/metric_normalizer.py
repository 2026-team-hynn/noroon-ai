from __future__ import annotations

import logging
from decimal import Decimal

logger = logging.getLogger(__name__)


class MetricNormalizer:
    """
    Metric별 Min-Max 정규화를 수행한다.
    """

    @staticmethod
    def normalize(
        metric_values: dict[str, Decimal],
    ) -> dict[str, float]:
        """
        Parameters
        ----------
        metric_values
            {
                region_code: metric_value
            }

        Returns
        -------
        dict[str, float]
            {
                region_code: normalized_value
            }
        """

        if not metric_values:
            logger.warning("Metric values are empty.")
            return {}

        values = [float(v) for v in metric_values.values()]

        min_value = min(values)
        max_value = max(values)

        logger.info(
            "Normalize metric (min=%s, max=%s)",
            min_value,
            max_value,
        )

        # 모든 값이 동일한 경우
        if min_value == max_value:
            logger.warning(
                "All metric values are identical."
            )
            return {
                region_code: 0.0
                for region_code in metric_values
            }

        normalized = {}

        for region_code, value in metric_values.items():

            normalized[region_code] = (
                float(value) - min_value
            ) / (max_value - min_value)

        return normalized