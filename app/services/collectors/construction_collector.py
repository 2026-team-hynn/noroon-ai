from datetime import datetime

import json

from app.services.collectors.construction_client import (
    ConstructionClient,
)

from app.utils.logger import (
    get_logger,
)

logger = get_logger(__name__)


class ConstructionCollector:

    def __init__(self):

        self.client = ConstructionClient()

    def collect(self) -> list[dict]:

        page_no = 1

        rows = []

        while True:

            response = self.client.get_construction_sites(
                page_no=page_no,
            )

            parsed = json.loads(response)

            items = (
                parsed
                .get("body", {})
                .get("items", [])
            )

            if not items:
                break

            rows.extend(
                self._filter_active(items)
            )

            total_count = (
                parsed
                .get("body", {})
                .get("totalCount", 0)
            )

            if (
                page_no
                * len(items)
                >= total_count
            ):
                break

            page_no += 1

        logger.info(
            "construction parsed=%s",
            len(rows),
        )

        return rows

    @staticmethod
    def _filter_active(
        rows: list[dict],
    ) -> list[dict]:

        today = int(
            datetime.now().strftime(
                "%Y%m%d"
            )
        )

        results = []

        for row in rows:

            try:

                begin = int(
                    row["BGNCST_YMD"]
                )

                end = int(
                    row["CMCN_PRNMNT_YMD"]
                )

            except (
                ValueError,
                TypeError,
                KeyError,
            ):
                continue

            if begin <= today <= end:

                results.append(
                    {
                        "admin_code": row[
                            "STDG_CD"
                        ],
                    }
                )

        return results