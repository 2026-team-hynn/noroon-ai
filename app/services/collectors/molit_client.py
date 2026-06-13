import requests

from app.core.config import settings


class MolitClient:
    BASE_URL = (
        "https://apis.data.go.kr/1613000/"
        "RTMSDataSvcOffiRent/"
    )

    def get_officetel_rent(
        self,
        lawd_cd: str,
        deal_ymd: str,
        page_no: int = 1,
        num_of_rows: int = 100,
    ) -> str:
        response = requests.get(
            self.BASE_URL
            + "getRTMSDataSvcOffiRent",
            params={
                "serviceKey": settings.MOLIT_API_KEY,
                "LAWD_CD": lawd_cd,
                "DEAL_YMD": deal_ymd,
                "pageNo": page_no,
                "numOfRows": num_of_rows,
            },
            timeout=30,
        )

        response.raise_for_status()

        with open(
            "officetel_response.xml",
            "w",
            encoding="utf-8",
        ) as file:
            file.write(response.text)

        return response.text