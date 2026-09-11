import requests
from requests.exceptions import JSONDecodeError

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

        try:
            response = requests.get(
                url,
                timeout=settings.REQUEST_TIMEOUT,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            raise RuntimeError(
                "Seoul district API request failed "
                f"({type(exc).__name__})"
            ) from None

        try:
            data = response.json()
        except JSONDecodeError:
            body_preview = response.text[:200].replace(
                "\n",
                " ",
            )
            raise RuntimeError(
                "Seoul district API returned a non-JSON response "
                f"(status={response.status_code}, "
                f"content_type={response.headers.get('content-type')!r}, "
                f"body={body_preview!r})"
            ) from None

        result = data.get("RESULT")
        if result and result.get("CODE") != "INFO-000":
            raise RuntimeError(
                "Seoul district API returned an error "
                f"(code={result.get('CODE')!r}, "
                f"message={result.get('MESSAGE')!r})"
            )

        service_data = data.get("districtEmd")

        if not service_data:
            return []

        return service_data.get("row", [])
