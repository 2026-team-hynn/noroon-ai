from collections import defaultdict

from sqlalchemy.orm import Session

from app.repositories.dataset_repository import (
    DatasetRepository,
)
from app.services.collectors.commercial_collector import (
    CommercialCollector,
)
from app.services.commercial_category_mapper import (
    CommercialCategoryMapper,
)
from app.utils.logger import get_logger

from app.utils.region_mapper import (
    RegionMapper,
)

logger = get_logger(__name__)


class CommercialPipeline:

    DATASET_CODE = "commercial"
    DATA_VERSION = "2025"

    @classmethod
    def run(
        cls,
        db: Session,
    ) -> None:

        collector = CommercialCollector()

        rows = collector.collect()

        grouped = defaultdict(
            lambda: defaultdict(int)
        )

        for row in rows:

            metric_key = (
                CommercialCategoryMapper.get_metric_key(
                    inds_lcls_cd=row[
                        "inds_lcls_cd"
                    ],
                    inds_mcls_cd=row[
                        "inds_mcls_cd"
                    ],
                    inds_scls_cd=row[
                        "inds_scls_cd"
                    ],
                )
            )

            if metric_key is None:
                continue

            region_code = (
                RegionMapper.find_region_code_by_legal_dong_code(
                    db=db,
                    legal_dong_code=row["ldong_cd"],
                )
            )

            if region_code is None:
                continue

            grouped[
                region_code
            ][
                metric_key
            ] += 1

        for (
            region_code,
            metrics,
        ) in grouped.items():

            for (
                metric_key,
                metric_value,
            ) in metrics.items():

                DatasetRepository.upsert_metric(
                    db=db,
                    dataset_code=cls.DATASET_CODE,
                    region_code=region_code,
                    metric_key=metric_key,
                    metric_value=metric_value,
                    aggregation_method="count",
                    normalization_method=None,
                    data_version=cls.DATA_VERSION,
                )

        db.commit()

        logger.info(
            "Commercial pipeline finished."
        )