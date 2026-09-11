import xml.etree.ElementTree as ET

from app.core.config import settings
from app.services.collectors.molit_client import (
    MolitClient,
)
from app.utils.logger import (
    get_logger,
)
from app.core.constants.housing import (
    HousingType,
)


logger = get_logger(__name__)


class HousingCollector:

    def __init__(self) -> None:

        self.client = MolitClient()

        self.collectors = {
            HousingType.OFFICETEL: self.client.get_officetel_rent,
            HousingType.ROWHOUSE: self.client.get_rowhouse_rent,
            HousingType.APARTMENT: self.client.get_apartment_rent,
        }

    def collect(
        self,
        housing_type: str,
        lawd_cd: str,
        deal_ymd: str,
    ) -> list[dict]:

        if housing_type not in self.collectors:

            raise ValueError(
                f"Unsupported housing type : {housing_type}"
            )

        page_no = 1
        results = []

        while True:
            xml_text = self.collectors[
                housing_type
            ](
                lawd_cd=lawd_cd,
                deal_ymd=deal_ymd,
                page_no=page_no,
                num_of_rows=settings.PAGE_SIZE,
            )

            page_results = self._collect(
                xml_text=xml_text,
                housing_type=housing_type,
            )
            results.extend(page_results)

            root = ET.fromstring(xml_text)
            total_count = self._parse_int(
                root.findtext(".//totalCount", default="0")
            )
            num_of_rows = self._parse_int(
                root.findtext(
                    ".//numOfRows",
                    default=str(settings.PAGE_SIZE),
                )
            ) or settings.PAGE_SIZE

            if not page_results or page_no * num_of_rows >= total_count:
                break

            page_no += 1

        logger.info(
            "%s total parsed=%s pages=%s",
            housing_type,
            len(results),
            page_no,
        )

        return results

    def _collect(
        self,
        xml_text: str,
        housing_type: str,
    ) -> list[dict]:

        root = ET.fromstring(xml_text)

        results = []

        for item in root.findall(".//item"):

            deposit = self._parse_money(
                item.findtext(
                    "deposit",
                    default="0",
                )
            )

            monthly_rent = self._parse_money(
                item.findtext(
                    "monthlyRent",
                    default="0",
                )
            )

            contract_term = (
                self._parse_contract_term(
                    item.findtext(
                        "contractTerm",
                        default="",
                    )
                )
            )

            monthly_cost = (
                self._calculate_monthly_cost(
                    deposit,
                    monthly_rent,
                    contract_term,
                )
            )

            results.append(
                {
                    "housing_type": housing_type,
                    "sgg_cd": item.findtext(
                        "sggCd",
                        default="",
                    ),
                    "umd_nm": item.findtext(
                        "umdNm",
                        default="",
                    ),
                    "deposit": deposit,
                    "monthly_rent": monthly_rent,
                    "contract_term": contract_term,
                    "monthly_cost": monthly_cost,
                    "deal_year": item.findtext(
                        "dealYear",
                        default="",
                    ),
                    "deal_month": item.findtext(
                        "dealMonth",
                        default="",
                    ),
                }
            )

        logger.info(
            "%s parsed=%s",
            housing_type,
            len(results),
        )

        return results

    @staticmethod
    def _parse_money(
        value: str,
    ) -> int:

        if not value:
            return 0

        return int(
            value.replace(
                ",",
                "",
            ).strip()
        )

    @staticmethod
    def _parse_int(value: str | None) -> int:
        try:
            return int((value or "0").strip())
        except (TypeError, ValueError):
            return 0

    @staticmethod
    def _parse_contract_term(
        value: str,
    ) -> int:

        return 24

    @staticmethod
    def _calculate_monthly_cost(
        deposit: int,
        monthly_rent: int,
        contract_term: int,
    ) -> float:

        if monthly_rent == 0:

            return deposit / contract_term

        return (
            deposit
            + monthly_rent * contract_term
        ) / contract_term
