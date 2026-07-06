import math
import xml.etree.ElementTree as ET

from app.utils.logger import get_logger

logger = get_logger(__name__)

from app.services.collectors.commercial_client import (
    CommercialClient,
)
from app.core.constants.region import (
    RegionConstant,
)
from app.core.config import settings

class CommercialCollector:

    def __init__(self) -> None:

        self.client = CommercialClient()

    def collect(
    self,
    max_pages: int | None = None,
    ) -> list[dict]:
    
        rows = []
        logger.info(
            "===== Commercial Collection Started ====="
        )

        for signgu_cd in RegionConstant.SEOUL_SIGUNGU_CODES:

            logger.info(
                "Collecting signgu=%s",
                signgu_cd,
            )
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
                    default=str(settings.PAGE_SIZE),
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

            logger.info(
                "%s total_count=%s",
                signgu_cd,
                total_count,
            )
            logger.info(
                "%s total_pages=%s",
                signgu_cd,
                total_pages,
            )

            rows.extend(
                self._parse_items(root)
                )
            
            logger.info(
                "%s [%s/%s] rows=%s",
                signgu_cd,
                page_no,
                total_pages,
                len(rows),
                )
            
            for page_no in range(
                2,
                total_pages + 1,
            ):

                try:

                    xml = self.client.get_store_list(
                        signgu_cd=signgu_cd,
                        page_no=page_no,
                    )

                    root = ET.fromstring(xml)

                    parsed_rows = self._parse_items(
                        root,
                    )

                    rows.extend(
                        parsed_rows,
                    )

                except Exception as e:

                    logger.warning(
                        f"[SKIP] "
                        f"{signgu_cd} "
                        f"page={page_no}"
                    )

                    print(e)

                    continue

            logger.info(
                "%s [%s/%s] rows=%s",
                signgu_cd,
                page_no,
                total_pages,
                len(rows),
            )
        logger.info(
            "Commercial collected total_rows=%s",
            len(rows),
        )

        logger.info(
            "===== Commercial Collection Finished ====="
        )

        return rows
        
        
    @staticmethod
    def _parse_items(
        root: ET.Element,
    ) -> list[dict]:

        rows = []

        for item in root.findall(".//item"):

            rows.append(
                {
                    "ldong_cd": item.findtext(
                        "ldongCd",
                        default="",
                    ),
                    "ldong_nm": item.findtext(
                        "ldongNm",
                        default="",
                    ),
                    "inds_lcls_cd": item.findtext(
                        "indsLclsCd",
                        default="",
                    ),
                    "inds_mcls_cd": item.findtext(
                        "indsMclsCd",
                        default="",
                    ),
                    "inds_scls_cd": item.findtext(
                        "indsSclsCd",
                        default="",
                    ),
                }
            )

        return rows