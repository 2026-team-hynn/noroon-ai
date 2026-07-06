import time
from typing import Any

import requests

from app.utils.logger import get_logger
from app.core.config import settings

class BaseApiClient:
    DEFAULT_TIMEOUT = settings.REQUEST_TIMEOUT
    DEFAULT_RETRY_COUNT = settings.RETRY_COUNT

    def __init__(self, base_url: str):
        self.base_url = base_url
        self.logger = get_logger(self.__class__.__name__)

    def get(
        self,
        endpoint: str,
        params: dict[str, Any],
        timeout: int = DEFAULT_TIMEOUT,
    ) -> str:

        url = f"{self.base_url}/{endpoint}"

        last_exception = None

        for attempt in range(1, self.DEFAULT_RETRY_COUNT + 1):

            try:

                response = requests.get(
                    url,
                    params=params,
                    timeout=timeout,
                )

                self.logger.info(
                    "[%s/%s] GET %s",
                    attempt,
                    self.DEFAULT_RETRY_COUNT,
                    response.url,
                )

                response.raise_for_status()

                return response.text

            except requests.RequestException as exc:

                last_exception = exc

                self.logger.warning(
                    "Request failed (%s/%s)",
                    attempt,
                    self.DEFAULT_RETRY_COUNT,
                )

                if attempt != self.DEFAULT_RETRY_COUNT:
                    time.sleep(1)

        raise last_exception