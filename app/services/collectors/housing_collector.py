import xml.etree.ElementTree as ET

from app.services.collectors.molit_client import (
    MolitClient,
)


class HousingCollector:
    def __init__(self) -> None:
        self.client = MolitClient()

    def collect_officetel(
        self,
        lawd_cd: str,
        deal_ymd: str,
    ) -> list[dict]:
        return self._collect(
            xml_text=self.client.get_officetel_rent(
                lawd_cd=lawd_cd,
                deal_ymd=deal_ymd,
            ),
            housing_type="officetel",
        )

    def collect_rowhouse(
        self,
        lawd_cd: str,
        deal_ymd: str,
    ) -> list[dict]:
        return self._collect(
            xml_text=self.client.get_rowhouse_rent(
                lawd_cd=lawd_cd,
                deal_ymd=deal_ymd,
            ),
            housing_type="rowhouse",
        )

    def collect_apartment(
        self,
        lawd_cd: str,
        deal_ymd: str,
    ) -> list[dict]:
        return self._collect(
            xml_text=self.client.get_apartment_rent(
                lawd_cd=lawd_cd,
                deal_ymd=deal_ymd,
            ),
            housing_type="apartment",
        )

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

            contract_term = self._parse_contract_term(
                item.findtext(
                    "contractTerm",
                    default="",
                )
            )

            monthly_cost = self._calculate_monthly_cost(
                deposit=deposit,
                monthly_rent=monthly_rent,
                contract_term=contract_term,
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
                }
            )

        return results

    def _parse_money(
        self,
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

    def _parse_contract_term(
        self,
        value: str,
    ) -> int:
        if not value:
            return 24

        value = value.strip()

        if not value:
            return 24

        return 24

    def _calculate_monthly_cost(
        self,
        deposit: int,
        monthly_rent: int,
        contract_term: int,
    ) -> float:
        if monthly_rent == 0:
            return deposit / contract_term

        return (
            deposit
            + (monthly_rent * contract_term)
        ) / contract_term