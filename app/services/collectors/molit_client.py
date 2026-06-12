import requests

from app.core.config import settings


class MolitClient:
    BASE_URL = (
        "https://apis.data.go.kr/1613000/"
    )

    def get(
        self,
        endpoint: str,
        params: dict,
    ) -> dict:
        request_params = {
            **params,
            "serviceKey": settings.MOLIT_API_KEY,
            "_type": "json",
        }

        response = requests.get(
            f"{self.BASE_URL}{endpoint}",
            params=request_params,
            timeout=30,
        )

        response.raise_for_status()

        return response.json()