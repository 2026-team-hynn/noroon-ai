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
        xml_text = self.client.get_officetel_rent(
            lawd_cd=lawd_cd,
            deal_ymd=deal_ymd,
        )

        return self.parse_officetel_response(
            xml_text=xml_text,
        )

    def parse_officetel_response(
        self,
        xml_text: str,
    ) -> list[dict]:
        root = ET.fromstring(
            xml_text,
        )

        items = root.findall(
            ".//item",
        )

        results: list[dict] = []

        for item in items:
            deposit = self._parse_money(
                item.findtext(
                    "deposit",
                    default="0",
                ),
            )

            monthly_rent = self._parse_money(
                item.findtext(
                    "monthlyRent",
                    default="0",
                ),
            )

            results.append(
                {
                    "sgg_cd": item.findtext(
                        "sggCd",
                        default="",
                    ),
                    "sgg_name": item.findtext(
                        "sggNm",
                        default="",
                    ),
                    "umd_nm": item.findtext(
                        "umdNm",
                        default="",
                    ),
                    "deposit": deposit,
                    "monthly_rent": monthly_rent,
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
        value = value.strip()

        if not value:
            return 0

        return int(
            value.replace(
                ",",
                "",
            )
        )