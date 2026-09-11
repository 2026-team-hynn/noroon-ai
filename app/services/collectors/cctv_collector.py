from app.services.collectors.cctv_client import (
    CctvClient,
)
from app.utils.logger import (
    get_logger,
)


logger = get_logger(__name__)


class CctvCollector:

    def __init__(self):
        self.client = CctvClient()

    def collect(
        self,
    ) -> list[dict]:

        page_no = 1

        all_rows = []

        while True:

            response = (
                self.client.get_cctv_stats(
                    page_no=page_no,
                )
            )

            if not isinstance(response, dict):
                logger.warning(
                    "CCTV API response is not dict "
                    "(page=%s)",
                    page_no,
                )
                break

            header = response.get(
                "header",
                {},
            )

            result_code = str(
                header.get(
                    "resultCode",
                    "",
                )
            ).strip()

            if result_code != "00":
                logger.warning(
                    "CCTV API error "
                    "(page=%s code=%s message=%s)",
                    page_no,
                    result_code,
                    header.get("resultMsg"),
                )
                break

            items = response.get(
                "body"
            )

            if not isinstance(items, list):
                logger.warning(
                    "CCTV API body is not a list "
                    "(page=%s type=%s)",
                    page_no,
                    type(items).__name__,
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
                    cctv_count = float(
                        stats_value
                    )
                except (
                    TypeError,
                    ValueError,
                ):
                    continue

                all_rows.append(
                    {
                        "admin_code": str(
                            admin_code
                        ).strip(),
                        "year": year,
                        "cctv_count": cctv_count,
                    }
                )

            logger.info(
                "CCTV page=%s rows=%s total=%s",
                page_no,
                len(items),
                len(all_rows),
            )

            page_no += 1

        if not all_rows:
            logger.info(
                "CCTV collected rows=0"
            )
            return []

        latest_year = max(
            row["year"]
            for row in all_rows
        )

        rows = [
            row
            for row in all_rows
            if row["year"] == latest_year
        ]

        logger.info(
            "CCTV latest year=%s "
            "all_rows=%s latest_rows=%s",
            latest_year,
            len(all_rows),
            len(rows),
        )

        return rows