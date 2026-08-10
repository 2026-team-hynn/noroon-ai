from app.services.collectors.middleschool_client import (
    MiddleschoolClient,
)

from app.utils.logger import (
    get_logger,
)


logger = get_logger(__name__)


class MiddleschoolCollector:

    PAGE_SIZE = 1000

    def __init__(self):

        self.client = MiddleschoolClient()

    def collect(
        self,
        target_year: int,
    ) -> list[dict]:

        page_no = 1

        rows = []

        while True:

            response = self.client.get_middleschool_count(
                page_no=page_no,
                num_of_rows=self.PAGE_SIZE,
            )

            body = response.get(
                "body"
            )

            if body is None:

                logger.error(
                    "Middleschool API response body is None: %s",
                    response,
                )

                break

            if isinstance(
                body,
                list,
            ):

                items = body

            elif isinstance(
                body,
                dict,
            ):

                items = body.get(
                    "items",
                    [],
                )

            else:

                logger.error(
                    "Unexpected Middleschool API body type: %s",
                    type(body).__name__,
                )

                break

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

                if year != target_year:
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

                    middleschool_count = float(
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
                        "middleschool_count": middleschool_count,
                    }
                )

            logger.info(
                "Middleschool page=%s rows=%s total=%s",
                page_no,
                len(items),
                len(rows),
            )

            if len(items) < self.PAGE_SIZE:
                break

            page_no += 1

        logger.info(
            "Middleschool collected rows=%s",
            len(rows),
        )

        return rows