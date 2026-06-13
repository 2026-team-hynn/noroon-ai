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
    ) -> dict:
        return self.client.get_officetel_rent(
            lawd_cd=lawd_cd,
            deal_ymd=deal_ymd,
        )