from collections import defaultdict

from sqlalchemy.orm import Session

from app.services.collectors.cctv_collector import (
    CctvCollector,
)
from app.services.collectors.flood_collector import (
    FloodCollector,
)
from app.services.cctv_aggregator import (
    CctvAggregator,
)
from app.services.flood_aggregator import (
    FloodAggregator,
)
from app.services.safety_cleaned_dataset_service import (
    SafetyCleanedDatasetService,
)
from app.utils.logger import (
    get_logger,
)
from app.utils.region_mapper import (
    RegionMapper,
)

logger = get_logger(__name__)


class SafetyPipeline:

    @classmethod
    def run(
        cls,
        db: Session,
    ) -> None:

        logger.info(
            "===== Safety Pipeline Started ====="
        )

        metric_jobs = [
            (
                "Flood",
                FloodCollector(),
                FloodAggregator,
            ),
            (
                "CCTV",
                CctvCollector(),
                CctvAggregator,
            ),
        ]

        for (
            metric_name,
            collector,
            aggregator,
        ) in metric_jobs:

            cls.process_metrics(
                db=db,
                metric_name=metric_name,
                rows=collector.collect(),
                aggregator=aggregator,
            )

        db.commit()

        logger.info(
            "===== Safety Pipeline Finished ====="
        )

    @classmethod
    def process_metrics(
        cls,
        db: Session,
        metric_name: str,
        rows: list[dict],
        aggregator,
    ) -> None:

        logger.info(
            "%s rows=%s",
            metric_name,
            len(rows),
        )

        mapped_count = 0
        failed_count = 0

        region_rows = defaultdict(list)

        for row in rows:

            region_code = (
                RegionMapper.find_region_code_by_legal_dong_code(
                    db=db,
                    legal_dong_code=row[
                        "admin_code"
                    ],
                )
            )

            if region_code is None:

                failed_count += 1

                continue

            region_rows[
                region_code
            ].append(
                row
            )

            mapped_count += 1

        logger.info(
            "%s region mapping completed "
            "(mapped=%s failed=%s)",
            metric_name,
            mapped_count,
            failed_count,
        )

        saved_count = 0

        for (
            region_code,
            region_metric_rows,
        ) in region_rows.items():

            metrics = (
                aggregator.build_metrics(
                    region_metric_rows
                )
            )

            if not metrics:
                continue

            SafetyCleanedDatasetService.save_region_metrics(
                db=db,
                region_code=region_code,
                metrics=metrics,
            )

            saved_count += 1

        logger.info(
            "%s metrics saved (regions=%s)",
            metric_name,
            saved_count,
        )