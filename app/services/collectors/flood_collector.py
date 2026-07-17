from datetime import datetime

from app.services.collectors.flood_client import (
    FloodClient,
)
from app.utils.logger import (
    get_logger,
)

logger = get_logger(__name__)


class FloodCollector:

    def __init__(self):

        self.client = FloodClient()

    def collect(
        self,
    ) -> list[dict]:

        current_year = (
            datetime.now().year
        )

        page_no = 1

        rows = []

        while True:

            response = (
                self.client.get_flood_events(
                    page_no=page_no,
                )
            )

            body = (
                response.get("body", {})
            )

            items = (
                body.get("items", [])
            )

            if not items:
                break

            for item in items:

                try:

                    year = int(
                        item["MSTN_YR"]
                    )

                except (
                    KeyError,
                    ValueError,
                    TypeError,
                ):
                    continue

                if year < current_year - 2:
                    continue

                admin_code = item.get(
                    "DAM_RGN_DONG_CD"
                )

                if not admin_code:
                    continue

                rows.append(
                    {
                        "admin_code": admin_code,
                        "year": year,
                    }
                )

            logger.info(
                "Flood page=%s rows=%s total=%s",
                page_no,
                len(items),
                len(rows),
            )

            page_no += 1

        logger.info(
            "Flood collected rows=%s",
            len(rows),
        )

        return rows