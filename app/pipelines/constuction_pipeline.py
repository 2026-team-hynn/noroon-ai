from sqlalchemy.orm import Session

from app.services.collectors.construction_collector import (
    ConstructionCollector,
)
from app.services.construction_service import (
    ConstructionService,
)

from app.utils.logger import (
    get_logger,
)

from app.utils.region_mapper import (
    RegionMapper,
)

from app.services.construction_aggregator import (
    ConstructionAggregator,
)

from collections import defaultdict


logger = get_logger(__name__)


class ConstructionPipeline:

    @classmethod
    def run(
        cls,
        db: Session,
    ) -> None:

        logger.info(
            "===== Construction Pipeline Started ====="
        )

        collector = ConstructionCollector()

        rows = collector.collect()

        logger.info(
            "construction rows=%s",
            len(rows),
        )

        region_rows = defaultdict(list)

        for row in rows:

            region = RegionMapper.find_region_by_admin_code(
                db=db,
                admin_code=row["admin_code"],
            )

            if region is None:
                continue

            region_rows[
                region.region_code
            ].append(row)

        for region_code, region_items in region_rows.items():

            metrics = (
                ConstructionAggregator.build_metrics(
                    region_items
                )
            )

            ConstructionService.save_region_metrics(
                db=db,
                region_code=region_code,
                metrics=metrics,
            )

        db.commit()

        logger.info(
            "Construction metrics saved"
        )

        logger.info(
            "===== Construction Pipeline Finished ====="
        )