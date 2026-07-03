from typing import Any

import requests

from app.utils.logger import get_logger


class BaseApiClient:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.logger = get_logger(self.__class__.__name__)

    def get(
        self,
        endpoint: str,
        params: dict[str, Any],
        timeout: int = 30,
    ) -> str:
        response = requests.get(
            f"{self.base_url}/{endpoint}",
            params=params,
            timeout=timeout,
        )

        self.logger.info(
            "GET %s",
            response.url,
        )

        if response.status_code != 200:
            self.logger.error(response.text)

        response.raise_for_status()

        return response.text