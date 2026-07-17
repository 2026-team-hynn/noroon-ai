from collections import defaultdict

from sqlalchemy.orm import Session

from app.repositories.dataset_repository import (
    DatasetRepository,
)
from app.utils.region_mapper import (
    RegionMapper,
)
from app.utils.logger import (
    get_logger,
)
from app.core.constants.dataset import (
    DatasetCode,
)

from app.core.constants.metric import (
    MetricKey,
)
from app.core.constants.aggregation import (
    AggregationMethod,
)

from app.core.constants.normalization import (
    NormalizationMethod,
)
from app.core.config import (
    settings,
)

logger = get_logger(__name__)

class NoiseService:

    DATASET_CODE = DatasetCode.NOISE
    DATA_VERSION = settings.DATA_VERSION

    @classmethod
    def group_by_district(
        cls,
        rows: list[dict],
    ) -> dict[str, int]:

        grouped = defaultdict(int)

        for row in rows:

            grouped[
                row["district_name"]
            ] += int(
                row["complaint_count"]
            )

        return dict(grouped)

    @classmethod
    def save_noise_metrics(
        cls,
        db: Session,
        district_name: str,
        complaint_count: int,
    ) -> int:

        sigungu_code = (
            RegionMapper.find_sigungu_code(
                db=db,
                sigungu_name=district_name,
            )
        )
        logger.info(
            "district=%s sigungu=%s",
            district_name,
            sigungu_code,
        )

        if sigungu_code is None:

            logger.warning(
                "sigungu not found : %s",
                district_name,
            )

            return 0
        
        regions = (
            RegionMapper.find_regions_by_sigungu(
                db=db,
                sigungu_code=sigungu_code,
            )
        )
        logger.info(
            "district=%s region_count=%d",
            district_name,
            len(regions),
        )
        if not regions:
            print(
                f"[WARN] no regions : {district_name}"
            )
            return
        
        saved_count = 0

        for region in regions:

            DatasetRepository.upsert_metric(
                db=db,
                dataset_code=cls.DATASET_CODE,
                region_code=region.region_code,
                metric_key=MetricKey.NOISE_COMPLAINT_COUNT,
                metric_value=float(
                    complaint_count
                ),
                aggregation_method=AggregationMethod.DISTRICT_COPY,
                normalization_method=NormalizationMethod.NONE,
                data_version=cls.DATA_VERSION,
            )
            saved_count += 1

        return saved_count