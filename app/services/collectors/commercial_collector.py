SEOUL_SIGUNGU_CODES = [
    "11110",
    "11140",
    "11170",
    "11200",
    "11215",
    "11230",
    "11260",
    "11290",
    "11305",
    "11320",
    "11350",
    "11380",
    "11410",
    "11440",
    "11470",
    "11500",
    "11530",
    "11545",
    "11560",
    "11590",
    "11620",
    "11650",
    "11680",
    "11710",
    "11740",
]

import math
import xml.etree.ElementTree as ET

from app.services.collectors.commercial_client import (
    CommercialClient,
)


class CommercialCollector:

    def __init__(self) -> None:

        self.client = CommercialClient()

    def collect(
    self,
    max_pages: int | None = None,
) -> list[dict]:
    
        rows = []

        for signgu_cd in self.SEOUL_SIGUNGU_CODES:

            print(f"\n=== {signgu_cd} ===")

            first_xml = self.client.get_store_list(
                signgu_cd=signgu_cd,
                page_no=1,
            )

            root = ET.fromstring(first_xml)

            total_count = int(
                root.findtext(
                    ".//totalCount",
                    default="0",
                )
            )

            num_of_rows = int(
                root.findtext(
                    ".//numOfRows",
                    default="1000",
                )
            )

            total_pages = math.ceil(
                total_count / num_of_rows
            )

            if max_pages is not None:
                total_pages = min(
                    total_pages,
                    max_pages,
                )

            print(
                f"{signgu_cd}: total_count={total_count}"
            )

            rows.extend(
                self._parse_items(root)
                )

            for page_no in range(
                2,
                total_pages + 1,
            ):

                xml = self.client.get_store_list(
                    signgu_cd=signgu_cd,
                    page_no=page_no,
                )

                root = ET.fromstring(xml)

                rows.extend(
                    self._parse_items(root)
                )

            print(
                f"{signgu_cd}: collected={len(rows)}"
            )

        return rows