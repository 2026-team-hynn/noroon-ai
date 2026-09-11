import time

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
        num_of_rows: int = settings.PAGE_SIZE,
    ) -> str:

        for attempt in range(3):

            try:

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
                    timeout=settings.REQUEST_TIMEOUT,
                )

                response.raise_for_status()

                return response.text

            except requests.RequestException:

                print(
                    f"[Retry {attempt + 1}/3] "
                    f"{signgu_cd} "
                    f"page={page_no}"
                )

                time.sleep(2)

        raise RuntimeError(
            f"Commercial API failed "
            f"({signgu_cd}, page={page_no})"
        )