import requests

from app.utils.logger import get_logger

logger = get_logger(__name__)


class RegionClient:

    BASE_URL = "http://localhost:3000"

    def get_regions_by_admin_code(
        self,
        admin_code: str,
    ) -> list[dict]:

        url = (
            f"{self.BASE_URL}"
            f"/region/admin/{admin_code}"
        )

        response = requests.get(
            url,
            timeout=10,
        )

        response.raise_for_status()

        regions = response.json()

        logger.info(
            "Region API admin_code=%s -> %s regions",
            admin_code,
            len(regions),
        )

        return regions