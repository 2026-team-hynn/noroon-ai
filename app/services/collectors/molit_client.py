import requests

from app.core.config import settings


class MolitClient:
    BASE_URL = "https://apis.data.go.kr/1613000"

    def _request(
        self,
        service_name: str,
        operation_name: str,
        lawd_cd: str,
        deal_ymd: str,
        page_no: int = 1,
        num_of_rows: int = 100,
    ) -> str:
        response = requests.get(
            (
                f"{self.BASE_URL}/"
                f"{service_name}/"
                f"{operation_name}"
            ),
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

        return response.text

    def get_officetel_rent(
        self,
        lawd_cd: str,
        deal_ymd: str,
    ) -> str:
        return self._request(
            service_name="RTMSDataSvcOffiRent",
            operation_name="getRTMSDataSvcOffiRent",
            lawd_cd=lawd_cd,
            deal_ymd=deal_ymd,
        )

    def get_rowhouse_rent(
        self,
        lawd_cd: str,
        deal_ymd: str,
    ) -> str:
        return self._request(
            service_name="RTMSDataSvcRHRent",
            operation_name="getRTMSDataSvcRHRent",
            lawd_cd=lawd_cd,
            deal_ymd=deal_ymd,
        )

    def get_apartment_rent(
        self,
        lawd_cd: str,
        deal_ymd: str,
    ) -> str:
        return self._request(
            service_name="RTMSDataSvcAptRent",
            operation_name="getRTMSDataSvcAptRent",
            lawd_cd=lawd_cd,
            deal_ymd=deal_ymd,
        )