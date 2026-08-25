from datetime import datetime

import json

from app.core.config import settings
from app.services.collectors.construction_client import (
    ConstructionClient,
)

from app.utils.logger import (
    get_logger,
)

logger = get_logger(__name__)


class ConstructionCollector:

    PAGE_SIZE = settings.PAGE_SIZE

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

            body = parsed.get("body")

            if isinstance(body, list):
                items = body
                total_count = None
            elif isinstance(body, dict):
                items = body.get("items", [])
                total_count = body.get("totalCount")
            else:
                logger.warning(
                    "Construction API body has unexpected type "
                    "(page=%s type=%s)",
                    page_no,
                    type(body).__name__,
                )
                break

            if not items:
                break

            rows.extend(
                self._filter_active(items)
            )

            if total_count is not None and (
                page_no * self.PAGE_SIZE >= int(total_count)
            ):
                break

            if total_count is None and len(items) < self.PAGE_SIZE:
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
