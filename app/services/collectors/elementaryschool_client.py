import requests

from app.core.config import (
    settings,
)


class ElementaryschoolClient:

    BASE_URL = (
        "https://www.safetydata.go.kr/V2/api/DSSP-IF-00363"
    )

    def get_elementaryschool_count(
        self,
        page_no: int,
        num_of_rows: int,
    ) -> dict:

        response = requests.get(
            self.BASE_URL,
            params={
                "serviceKey": (
                    settings.MOIS_ELEMENTARY_SCHOOL_API_KEY
                ),
                "returnType": "json",
                "pageNo": page_no,
                "numOfRows": num_of_rows,
            },
            timeout=30,
            verify=False,
        )

        response.raise_for_status()

        return response.json()