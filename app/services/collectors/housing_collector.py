from app.services.collectors.molit_client import MolitClient
from app.services.housing_cost_calculator import (
    HousingCostCalculator,
)


class HousingCollector:
    def __init__(self) -> None:
        self.client = MolitClient()

    def collect_officetel(
        self,
        year: int,
    ) -> dict:
        return self.client.get(
            endpoint="getRTMSDataSvcOffiRent",
            params={
                "dealYear": year,
            },
        )

    def collect_rowhouse(
        self,
        year: int,
    ) -> dict:
        return self.client.get(
            endpoint="getRTMSDataSvcRHRent",
            params={
                "dealYear": year,
            },
        )

    def collect_apartment(
        self,
        year: int,
    ) -> dict:
        return self.client.get(
            endpoint="getRTMSDataSvcAptRent",
            params={
                "dealYear": year,
            },
        )

    def transform_items(
        self,
        items: list[dict],
    ) -> list[dict]:
        results = []

        for item in items:
            deposit = int(
                str(
                    item.get(
                        "deposit",
                        "0",
                    )
                ).replace(
                    ",",
                    "",
                )
            )

            monthly_rent = int(
                str(
                    item.get(
                        "monthlyRent",
                        "0",
                    )
                ).replace(
                    ",",
                    "",
                )
            )

            contract_term = (
                HousingCostCalculator.parse_contract_term(
                    item.get(
                        "contractTerm",
                        "",
                    )
                )
            )

            monthly_cost = (
                HousingCostCalculator.calculate(
                    deposit=deposit,
                    monthly_rent=monthly_rent,
                    contract_term=contract_term,
                )
            )

            results.append(
                {
                    "region_name": item.get(
                        "umdNm",
                    ),
                    "monthly_cost": monthly_cost,
                    "deposit": deposit,
                    "monthly_rent": monthly_rent,
                    "contract_term": contract_term,
                }
            )

        return results