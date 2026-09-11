from app.core.config import settings
from app.services.collectors.base_api_client import BaseApiClient


class MolitClient(BaseApiClient):
    def __init__(self):
        super().__init__(
            "https://apis.data.go.kr/1613000"
        )

    def _request(
        self,
        service_name: str,
        operation_name: str,
        api_key: str,
        lawd_cd: str,
        deal_ymd: str,
        page_no: int = 1,
        num_of_rows: int = settings.PAGE_SIZE,
) -> str:

        endpoint = (
        f"{service_name}/"
        f"{operation_name}"
    )

        return self.get(
        endpoint=endpoint,
        params={
            "serviceKey": api_key,
            "LAWD_CD": lawd_cd,
            "DEAL_YMD": deal_ymd,
            "pageNo": page_no,
            "numOfRows": num_of_rows,
        },
    )

    def get_officetel_rent(
        self,
        lawd_cd: str,
        deal_ymd: str,
        page_no: int = 1,
        num_of_rows: int = settings.PAGE_SIZE,
    ) -> str:
        return self._request(
            service_name="RTMSDataSvcOffiRent",
            operation_name="getRTMSDataSvcOffiRent",
            api_key=settings.MOLIT_OFFICETEL_API_KEY,
            lawd_cd=lawd_cd,
            deal_ymd=deal_ymd,
            page_no=page_no,
            num_of_rows=num_of_rows,
        )

    def get_rowhouse_rent(
        self,
        lawd_cd: str,
        deal_ymd: str,
        page_no: int = 1,
        num_of_rows: int = settings.PAGE_SIZE,
    ) -> str:
        return self._request(
            service_name="RTMSDataSvcRHRent",
            operation_name="getRTMSDataSvcRHRent",
            api_key=settings.MOLIT_ROWHOUSE_API_KEY,
            lawd_cd=lawd_cd,
            deal_ymd=deal_ymd,
            page_no=page_no,
            num_of_rows=num_of_rows,
        )

    def get_apartment_rent(
        self,
        lawd_cd: str,
        deal_ymd: str,
        page_no: int = 1,
        num_of_rows: int = settings.PAGE_SIZE,
    ) -> str:
        return self._request(
            service_name="RTMSDataSvcAptRent",
            operation_name="getRTMSDataSvcAptRent",
            api_key=settings.MOLIT_APARTMENT_API_KEY,
            lawd_cd=lawd_cd,
            deal_ymd=deal_ymd,
            page_no=page_no,
            num_of_rows=num_of_rows,
        )