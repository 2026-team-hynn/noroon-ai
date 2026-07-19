import requests

from app.core.config import settings


class BusPassengerClient:
    BASE_URL = "http://openapi.seoul.go.kr:8088"

    def get_bus_passenger(
        self,
        start_index: int,
        end_index: int,
        crtr_dd: str | None = None,
    ) -> dict:
        url = (
            f"{self.BASE_URL}/"
            f"{settings.SEOUL_OPEN_API_KEY}/"
            f"json/"
            f"tpssEmdBus/"
            f"{start_index}/"
            f"{end_index}"
        )

        if crtr_dd:
            url += f"/{crtr_dd}"

        response = requests.get(
            url,
            timeout=settings.REQUEST_TIMEOUT,
        )

        response.raise_for_status()

        return response.json()