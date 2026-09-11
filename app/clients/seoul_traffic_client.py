import requests
from requests.exceptions import JSONDecodeError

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

        try:
            response = requests.get(
                url,
                params=params,
                timeout=settings.REQUEST_TIMEOUT,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            raise RuntimeError(
                "Seoul traffic API request failed "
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
                "Seoul traffic API returned a non-JSON response "
                f"(status={response.status_code}, "
                f"content_type={response.headers.get('content-type')!r}, "
                f"body={body_preview!r})"
            ) from None

        result = data.get("RESULT")
        if result and result.get("CODE") != "INFO-000":
            raise RuntimeError(
                "Seoul traffic API returned an error "
                f"(code={result.get('CODE')!r}, "
                f"message={result.get('MESSAGE')!r})"
            )

        service_data = data.get("tpssEmdBus")

        if not service_data:
            return []

        rows = service_data.get("row", [])

        return rows
