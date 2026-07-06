import requests

from app.core.config import settings


class CommercialClient:

    BASE_URL = (
        "https://apis.data.go.kr/"
        "B553077/api/open/sdsc2/storeListInDong"
    )

    def get_store_list(
        self,
        signgu_cd: str,
        page_no: int = 1,
        num_of_rows: int = 1000,
    ) -> str:

        response = requests.get(
            self.BASE_URL,
            params={
                "serviceKey": settings.SEMAS_API_KEY,
                "divId": "signguCd",
                "key": signgu_cd,
                "pageNo": page_no,
                "numOfRows": num_of_rows,
                "type": "xml",
            },
            timeout=30,
        )

        response.raise_for_status()

        return response.text