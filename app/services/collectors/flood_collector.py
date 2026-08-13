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

        page_no = 1

        rows = []

        while True:

            response = (
                self.client.get_flood_events(
                    page_no=page_no,
                )
            )

            body = (
                response.get("body", [])
            )

            if not isinstance(body, list):
                logger.warning(
                    "Flood API body is not a list "
                    "(page=%s type=%s)",
                    page_no,
                    type(body).__name__,
                )
                break

            if not body:
                break

            for item in body:

                admin_code = item.get(
                    "DAM_RGN_DONG_CD"
                )

                if not admin_code:
                    continue

                year = item.get(
                    "MSTN_YR"
                )

                rows.append(
                    {
                        "admin_code": str(
                            admin_code
                        ).strip(),
                        "year": year,
                    }
                )

            logger.info(
                "Flood page=%s rows=%s total=%s",
                page_no,
                len(body),
                len(rows),
            )

            page_no += 1

        logger.info(
            "Flood collected rows=%s",
            len(rows),
        )

        return rows