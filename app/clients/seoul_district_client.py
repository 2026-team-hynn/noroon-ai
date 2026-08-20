import requests

from app.core.config import settings


class SeoulDistrictClient:
    """
    서울시 행정동 마스터 API Client
    """

    BASE_URL = "http://openapi.seoul.go.kr:8088"

    def __init__(
        self,
        api_key: str,
    ) -> None:
        self.api_key = api_key

    def get_districts(
        self,
        start_index: int = 1,
        end_index: int = 1000,
    ) -> list[dict]:
        url = (
            f"{self.BASE_URL}/"
            f"{self.api_key}/"
            f"json/districtEmd/"
            f"{start_index}/"
            f"{end_index}"
        )

        response = requests.get(
            url,
            timeout=settings.REQUEST_TIMEOUT,
        )

        response.raise_for_status()

        data = response.json()

        service_data = data.get("districtEmd")

        if not service_data:
            return []

        return service_data.get("row", [])