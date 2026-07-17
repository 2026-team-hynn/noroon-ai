from collections import defaultdict

from sqlalchemy.orm import Session

from app.services.flood_aggregator import (
    FloodAggregator,
)
from app.services.collectors.flood_collector import (
    FloodCollector,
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

        collector = FloodCollector()

        flood_rows = (
            collector.collect()
        )

        logger.info(
            "Flood rows=%s",
            len(flood_rows),
        )

        mapped_count = 0
        failed_count = 0

        region_rows = defaultdict(list)

        for row in flood_rows:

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
            "Region mapping completed "
            "(mapped=%s failed=%s)",
            mapped_count,
            failed_count,
        )

        region_count = 0

        for (
            region_code,
            rows,
        ) in region_rows.items():

            metrics = (
                FloodAggregator.build_metrics(
                    rows
                )
            )

            logger.info(
                "[%s] metrics=%s",
                region_code,
                metrics,
            )

            SafetyCleanedDatasetService.save_region_metrics(
                db=db,
                region_code=region_code,
                metrics=metrics,
            )

            region_count += 1

        db.commit()

        logger.info(
            "Safety metrics saved "
            "(regions=%s)",
            region_count,
        )

        logger.info(
            "===== Safety Pipeline Finished ====="
        )