from app.services.collectors.highschool_client import (
    HighschoolClient,
)

from app.utils.logger import (
    get_logger,
)


logger = get_logger(__name__)


class HighschoolCollector:

    PAGE_SIZE = 1000

    def __init__(self):

        self.client = HighschoolClient()

    def collect(
        self,
        target_year: int,
    ) -> list[dict]:

        page_no = 1

        rows = []

        while True:

            response = self.client.get_highschool_count(
                page_no=page_no,
                num_of_rows=self.PAGE_SIZE,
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

            # --------------------------------------------------
            # API 응답 구조 처리
            #
            # body가 list로 직접 오는 경우:
            # {
            #     "body": [...]
            # }
            #
            # body가 dict로 오는 경우:
            # {
            #     "body": {
            #         "items": [...]
            #     }
            # }
            # --------------------------------------------------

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
                    "Unexpected Highschool API body type: %s",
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

            # 마지막 페이지이면 종료
            if len(items) < self.PAGE_SIZE:
                break

            page_no += 1

        logger.info(
            "Highschool collected rows=%s",
            len(rows),
        )

        return rows