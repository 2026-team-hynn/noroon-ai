from app.core.constants.metric import MetricKey


class BusPassengerAggregator:

    @classmethod
    def build_metrics(
        cls,
        rows: list[dict],
    ) -> dict[str, float]:

        if not rows:
            return {}

        morning = sum(
            row["bus_psng_07"]
            + row["bus_psng_08"]
            + row["bus_psng_09"]
            + row["bus_psng_10"]
            for row in rows
        ) / (len(rows) * 4)

        evening = sum(
            row["bus_psng_17"]
            + row["bus_psng_18"]
            + row["bus_psng_19"]
            + row["bus_psng_20"]
            for row in rows
        ) / (len(rows) * 4)

        return {
            MetricKey.BUS_MORNING_PASSENGER: morning,
            MetricKey.BUS_EVENING_PASSENGER: evening,
        }