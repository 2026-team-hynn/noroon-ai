import requests

from app.core.config import settings


class CommercialClient:

    BASE_URL = (
        "https://apis.data.go.kr/"
        "B553077/api/open/sdsc2/storeListInDong"
    )

    def get_store_list(
        self,
        page_no: int = 1,
        num_of_rows: int = 1000,
        div_id: str = "ctprvnCd",
        key: str = "11",
    ) -> str:

        response = requests.get(
            self.BASE_URL,
            params={
                "serviceKey": settings.SEMAS_API_KEY,
                "divId": div_id,
                "key": key,
                "pageNo": page_no,
                "numOfRows": num_of_rows,
                "type": "xml",
            },
            timeout=30,
        )

        response.raise_for_status()

        return response.text