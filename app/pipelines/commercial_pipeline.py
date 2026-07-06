from collections import defaultdict

from sqlalchemy.orm import Session

from app.services.commercial_cleaned_dataset_service import (
    CommercialCleanedDatasetService,
)
from app.services.collectors.commercial_collector import (
    CommercialCollector,
)
from app.services.commercial_category_mapper import (
    CommercialCategoryMapper,
)
from app.utils.logger import get_logger

from app.services.commercial_report import (
    CommercialReport,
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
        logger.info(
            "===== Commercial Pipeline Started ====="
        )

        logger.info(
            "Collected rows=%s",
            len(rows),
        )
        restaurant_count = 0
        convenience_count = 0
        medical_count = 0
        education_count = 0

        saved_region_count = 0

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

            region_code = row["ldong_cd"]

            grouped[
                region_code
            ][
                metric_key
            ] += 1
            if metric_key == "restaurant_count":
                restaurant_count += 1

            elif metric_key == "convenience_facility_count":
                convenience_count += 1

            elif metric_key == "medical_facility_count":
                medical_count += 1

            elif metric_key == "education_leisure_facility_count":
                education_count += 1

        logger.info(
            "Category mapping completed "
            "(regions=%s)",
            len(grouped),
        )

        for (
            region_code,
            metrics,
        ) in grouped.items():

            CommercialCleanedDatasetService.save_region_metrics(
                db=db,
                region_code=region_code,
                metrics=metrics,
            )
            saved_region_count += 1

        db.commit()
        logger.info(
            "Commercial metrics saved "
            "(regions=%s)",
            saved_region_count,
        )
        CommercialReport.print_summary(
            restaurant_count=restaurant_count,
            convenience_count=convenience_count,
            medical_count=medical_count,
            education_count=education_count,
            saved_region_count=saved_region_count,
        )
        
        logger.info(
            "===== Commercial Pipeline Finished ====="
        )