import requests

from app.core.config import (
    settings,
)


class CctvClient:

    BASE_URL = (
        "https://www.safetydata.go.kr/V2/api/DSSP-IF-00506"
    )

    def get_cctv_stats(
        self,
        page_no: int,
        num_of_rows: int = 1000,
    ) -> dict:

        response = requests.get(
            self.BASE_URL,
            params={
                "serviceKey": settings.SAFETY_DATA_API_KEY,
                "returnType": "json",
                "pageNo": page_no,
                "numOfRows": num_of_rows,
            },
            timeout=30,
            verify=False,
        )

        response.raise_for_status()

        return response.json()