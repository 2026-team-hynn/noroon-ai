import requests

from app.core.config import settings


class SeoulTrafficClient:
    """
    서울시 행정동별 버스 승차 승객수 API Client
    """

    BASE_URL = "http://openapi.seoul.go.kr:8088"

    def __init__(
        self,
        api_key: str,
    ) -> None:
        self.api_key = api_key

    def get_bus_passenger_data(
        self,
        start_index: int = 1,
        end_index: int = 1000,
        crtr_dd: str | None = None,
    ) -> list[dict]:
        url = (
            f"{self.BASE_URL}/"
            f"{self.api_key}/"
            f"json/tpssEmdBus/"
            f"{start_index}/"
            f"{end_index}"
        )

        params = {}

        if crtr_dd:
            params["CRTR_DD"] = crtr_dd

        response = requests.get(
            url,
            params=params,
            timeout=settings.REQUEST_TIMEOUT,
        )

        response.raise_for_status()

        data = response.json()

        service_data = data.get("tpssEmdBus")

        if not service_data:
            return []

        rows = service_data.get("row", [])

        return rows