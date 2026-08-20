from app.services.collectors.bus_passenger_client import (
    BusPassengerClient,
)

from app.utils.logger import (
    get_logger,
)

logger = get_logger(__name__)


class BusPassengerCollector:

    def __init__(self):

        self.client = BusPassengerClient()

    def collect(
        self,
        crtr_dd: str | None = None,
    ) -> list[dict]:

        start_index = 1
        num_of_rows = 1000

        rows = []

        while True:

            response = self.client.get_bus_passenger(
                start_index=start_index,
                end_index=start_index + num_of_rows - 1,
                crtr_dd=crtr_dd,
            )

            body = response.get(
                "tpssEmdBus",
            )

            if body is None:

                logger.error(
                    "BusPassenger API response body is None: %s",
                    response,
                )

                break

            items = body.get(
                "row",
                [],
            )

            if not items:
                break

            for item in items:

                admin_code = item.get(
                    "DONG_ID",
                )

                date = item.get(
                    "CRTR_DD",
                )

                if (
                    not admin_code
                    or not date
                ):
                    continue

                rows.append(
                    {
                        "admin_code": admin_code,
                        "date": date,
                        "bus_psng": float(item.get("BUS_PSNG", 0)),
                        "bus_psng_07": float(item.get("BUS_PSNG_07", 0)),
                        "bus_psng_08": float(item.get("BUS_PSNG_08", 0)),
                        "bus_psng_09": float(item.get("BUS_PSNG_09", 0)),
                        "bus_psng_10": float(item.get("BUS_PSNG_10", 0)),
                        "bus_psng_17": float(item.get("BUS_PSNG_17", 0)),
                        "bus_psng_18": float(item.get("BUS_PSNG_18", 0)),
                        "bus_psng_19": float(item.get("BUS_PSNG_19", 0)),
                        "bus_psng_20": float(item.get("BUS_PSNG_20", 0)),
                    }
                )

            logger.info(
                "BusPassenger start=%s rows=%s total=%s",
                start_index,
                len(items),
                len(rows),
            )

            if len(items) < num_of_rows:
                break

            start_index += num_of_rows

        logger.info(
            "BusPassenger collected rows=%s",
            len(rows),
        )

        return rows