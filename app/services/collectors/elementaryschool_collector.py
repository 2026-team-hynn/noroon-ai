from app.services.collectors.elementaryschool_client import (
    ElementaryschoolClient,
)

from app.utils.logger import (
    get_logger,
)


logger = get_logger(__name__)


class ElementaryschoolCollector:

    def __init__(self):

        self.client = ElementaryschoolClient()

    def collect(
        self,
        target_year: int,
    ) -> list[dict]:

        current_year = target_year

        page_no = 1

        rows = []

        while True:

            response = self.client.get_elementaryschool_count(
                page_no=page_no,
                num_of_rows=1000,
            )

            body = response.get(
                "body"
            )

            if body is None:

                logger.error(
                    "Elementaryschool API response body is None: %s",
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
                    "Unexpected Elementaryschool API body type: %s",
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

                    elementaryschool_count = float(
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
                        "elementaryschool_count": (
                            elementaryschool_count
                        ),
                    }
                )

            logger.info(
                "Elementaryschool page=%s rows=%s total=%s",
                page_no,
                len(items),
                len(rows),
            )

            if len(items) < 1000:
                break

            page_no += 1

        logger.info(
            "Elementaryschool collected rows=%s",
            len(rows),
        )

        return rows