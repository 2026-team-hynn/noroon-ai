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
                    "deposit": self._parse_money(
                        item.findtext(
                            "deposit",
                            default="0",
                        )
                    ),
                    "monthly_rent": self._parse_money(
                        item.findtext(
                            "monthlyRent",
                            default="0",
                        )
                    ),
                    "contract_term": item.findtext(
                        "contractTerm",
                        default="",
                    ),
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