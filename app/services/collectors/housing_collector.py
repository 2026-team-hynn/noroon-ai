from app.services.collectors.molit_client import MolitClient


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