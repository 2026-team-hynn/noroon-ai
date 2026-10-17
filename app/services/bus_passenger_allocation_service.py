from app.core.constants.metric import MetricKey


class BusPassengerAllocationService:
    METRIC_KEYS = (
        MetricKey.BUS_MORNING_PASSENGER,
        MetricKey.BUS_EVENING_PASSENGER,
    )

    @classmethod
    def allocate(
        cls,
        region_totals: dict[str, dict[str, float]],
        region_codes: list[str],
        district_metrics: dict[str, float],
    ) -> None:
        unique_region_codes = list(dict.fromkeys(region_codes))
        if not unique_region_codes:
            raise ValueError("버스 승객 수를 배분할 법정동이 없습니다.")

        allocation_count = len(unique_region_codes)
        allocated_metrics = {
            metric_key: district_metrics[metric_key] / allocation_count
            for metric_key in cls.METRIC_KEYS
        }

        for region_code in unique_region_codes:
            totals = region_totals.setdefault(
                region_code,
                {metric_key: 0.0 for metric_key in cls.METRIC_KEYS},
            )
            for metric_key, allocated_value in allocated_metrics.items():
                totals[metric_key] += allocated_value
