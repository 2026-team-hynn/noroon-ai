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


class ConstructionService:

    DATASET_CODE = DatasetCode.NOISE
    DATA_VERSION = settings.DATA_VERSION

    @classmethod
    def group_by_region(
        cls,
        db: Session,
        rows: list[dict],
    ) -> dict[str, int]:

        grouped = defaultdict(int)

        mapped = 0
        failed = 0

        for row in rows:

            region = RegionMapper.find_region_by_admin_code(
                db=db,
                admin_code=row["admin_code"],
            )

            if region is None:
                failed += 1
                continue

            grouped[
                region.region_code
            ] += 1

            mapped += 1

        logger.info(
            "Construction mapping completed "
            "(mapped=%s failed=%s)",
            mapped,
            failed,
        )

        return dict(grouped)

    @classmethod
    def save_metrics(
        cls,
        db: Session,
        grouped: dict[str, int],
    ) -> None:

        for region_code, count in grouped.items():

            DatasetRepository.upsert_metric(
                db=db,
                dataset_code=cls.DATASET_CODE,
                region_code=region_code,
                metric_key=MetricKey.NOISE_CONSTRUCTION_SITE_COUNT,
                metric_value=float(count),
                aggregation_method=AggregationMethod.COUNT,
                normalization_method=NormalizationMethod.NONE,
                data_version=cls.DATA_VERSION,
            )