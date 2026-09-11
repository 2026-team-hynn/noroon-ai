import requests


class BERegionClient:
    """
    BE Region API Client
    """

    def __init__(
        self,
        base_url: str,
    ) -> None:
        self.base_url = base_url.rstrip("/")

    def get_region_codes(
        self,
        admin_code: str,
    ) -> list[str]:
        response = requests.get(
            f"{self.base_url}/regions/admin/{admin_code}/region-codes",
            timeout=10,
        )

        response.raise_for_status()

        return response.json()