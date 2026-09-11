from app.core.config import settings
from app.services.collectors.base_api_client import (
    BaseApiClient,
)


class ConstructionClient(BaseApiClient):

    def __init__(self):

        super().__init__(
            "https://www.safetydata.go.kr"
        )

    def get_construction_sites(
        self,
        page_no: int = 1,
        num_of_rows: int = settings.PAGE_SIZE,
    ) -> str:

        return self.get(
            endpoint="V2/api/DSSP-IF-10684",
            params={
                "serviceKey": settings.MOIS_CONSTRUCTION_API_KEY,
                "pageNo": page_no,
                "numOfRows": num_of_rows,
                "returnType": "json",
            },
        )
