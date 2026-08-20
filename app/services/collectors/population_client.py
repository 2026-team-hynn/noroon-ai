import logging

import requests

from app.core.config import settings


logger = logging.getLogger(__name__)


class PopulationClient:

    BASE_URL = (
        "https://apis.data.go.kr/"
        "1741000/admmSexdAgePpltn/"
        "selectAdmmSexdAgePpltn"
    )

    TIMEOUT = (
        5,
        15,
    )

    def __init__(
        self,
        api_key: str | None = None,
    ) -> None:

        self.api_key = (
            api_key
            or settings.MOIS_API_KEY
        )

    def collect(
        self,
        admm_cd: str,
        srch_fr_ym: str,
        srch_to_ym: str,
        page_no: int = 1,
        num_of_rows: int = 100,
        level: str = "4",
        reg_se_cd: str = "1",
    ) -> list[dict]:

        params = {
            "serviceKey": self.api_key,
            "admmCd": admm_cd,
            "srchFrYm": srch_fr_ym,
            "srchToYm": srch_to_ym,
            "lv": level,
            "regSeCd": reg_se_cd,
            "type": "JSON",
            "numOfRows": num_of_rows,
            "pageNo": page_no,
        }

        try:

            response = requests.get(
                self.BASE_URL,
                params=params,
                timeout=self.TIMEOUT,
            )

            response.raise_for_status()

        except requests.RequestException as e:

            logger.warning(
                "Population API request failed "
                "(admm_cd=%s): %s",
                admm_cd,
                e,
            )

            return []

        try:

            data = response.json()

        except ValueError:

            logger.warning(
                "Population API returned "
                "invalid JSON (admm_cd=%s)",
                admm_cd,
            )

            return []

        return self._extract_rows(
            data
        )

    @staticmethod
    def _extract_rows(
        data: dict,
    ) -> list[dict]:

        response = data.get(
            "Response",
            {},
        )

        items = response.get(
            "items",
            {},
        )

        if isinstance(items, dict):

            rows = items.get(
                "item",
                [],
            )

        elif isinstance(items, list):

            rows = items

        else:

            rows = []

        if isinstance(rows, dict):

            return [rows]

        return rows