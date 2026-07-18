from datetime import datetime

from app.services.collectors.highschool_client import (
    HighschoolClient,
)

from app.utils.logger import (
    get_logger,
)

logger = get_logger(__name__)


class HighschoolCollector:

    def __init__(self):

        self.client = HighschoolClient()

    def collect(
        self,
    ) -> list[dict]:

        current_year = (
            datetime.now().year
        )

        page_no = 1

        rows = []

        while True:

            response = self.client.get_highschool_count(
                page_no=page_no,
                num_of_rows=1000,
            )

            body = response.get(
                "body"
            )

            if body is None:

                logger.error(
                    "Highschool API response body is None: %s",
                    response,
                )

                break

            items = body.get(
                "items",
                [],
            )

            if not items:
                break

            for item in items:

                try:

                    year = int(
                        item["YR"]
                    )

                except (
                    KeyError,
                    TypeError,
                    ValueError,
                ):
                    continue

                if year != current_year:
                    continue

                admin_code = item.get(
                    "DONG_CD"
                )

                stats_value = item.get(
                    "STATS_VL"
                )

                if (
                    not admin_code
                    or stats_value is None
                ):
                    continue

                try:

                    highschool_count = float(
                        stats_value
                    )

                except (
                    TypeError,
                    ValueError,
                ):
                    continue

                rows.append(
                    {
                        "admin_code": admin_code,
                        "year": year,
                        "highschool_count": highschool_count,
                    }
                )

            logger.info(
                "Highschool page=%s rows=%s total=%s",
                page_no,
                len(items),
                len(rows),
            )

            page_no += 1

        logger.info(
            "Highschool collected rows=%s",
            len(rows),
        )

        return rows