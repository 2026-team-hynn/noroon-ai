from collections import defaultdict

from sqlalchemy.orm import Session

from app.services.collectors.complaint_csv_collector import (
    ComplaintCsvCollector,
)
from app.services.collectors.construction_collector import (
    ConstructionCollector,
)
from app.services.complaint_aggregator import (
    ComplaintAggregator,
)
from app.services.construction_aggregator import (
    ConstructionAggregator,
)
from app.services.noise_cleaned_dataset_service import (
    NoiseCleanedDatasetService,
)
from app.utils.logger import (
    get_logger,
)
from app.utils.region_mapper import (
    RegionMapper,
)

logger = get_logger(__name__)


class NoisePipeline:

    @classmethod
    def run(
        cls,
        db: Session,
    ) -> None:

        logger.info(
            "===== Noise Pipeline Started ====="
        )

        complaint_rows = (
            ComplaintCsvCollector.collect()
        )

        construction_collector = (
            ConstructionCollector()
        )

        construction_rows = (
            construction_collector.collect()
        )

        logger.info(
            "Complaint rows=%s",
            len(complaint_rows),
        )

        logger.info(
            "Construction rows=%s",
            len(construction_rows),
        )

        complaint_region_rows = defaultdict(list)

        mapped_count = 0
        failed_count = 0

        for row in complaint_rows:

            sigungu_code = (
                RegionMapper.find_sigungu_code(
                    db=db,
                    sigungu_name=row[
                        "sigungu_name"
                    ],
                )
            )

            if sigungu_code is None:
                failed_count += 1
                continue

            regions = (
                RegionMapper.find_regions_by_sigungu(
                    db=db,
                    sigungu_code=sigungu_code,
                )
            )

            for region in regions:

                complaint_region_rows[
                    region.region_code
                ].append(row)

                mapped_count += 1

        logger.info(
            "Complaint mapping completed "
            "(mapped=%s failed=%s)",
            mapped_count,
            failed_count,
        )

        construction_region_rows = (
            defaultdict(list)
        )

        construction_failed = 0

        for row in construction_rows:

            region_code = (
                RegionMapper.find_region_code_by_legal_dong_code(
                    db=db,
                    legal_dong_code=row[
                        "admin_code"
                    ],
                )
            )

            if region_code is None:
                construction_failed += 1
                continue

            construction_region_rows[
                region_code
            ].append(row)

        logger.info(
            "Construction mapping completed "
            "(mapped=%s failed=%s)",
            len(construction_rows)
            - construction_failed,
            construction_failed,
        )

        region_codes = (
            set(
                complaint_region_rows.keys()
            )
            | set(
                construction_region_rows.keys()
            )
        )

        saved_count = 0

        for region_code in region_codes:

            metrics = {}

            if (
                region_code
                in complaint_region_rows
            ):

                metrics.update(
                    ComplaintAggregator.build_metrics(
                        complaint_region_rows[
                            region_code
                        ]
                    )
                )

            if (
                region_code
                in construction_region_rows
            ):

                metrics.update(
                    ConstructionAggregator.build_metrics(
                        construction_region_rows[
                            region_code
                        ]
                    )
                )

            if not metrics:
                continue

            logger.info(
                "[%s] metrics=%s",
                region_code,
                metrics,
            )

            NoiseCleanedDatasetService.save_region_metrics(
                db=db,
                region_code=region_code,
                metrics=metrics,
            )

            saved_count += 1

        db.commit()

        logger.info(
            "Noise metrics saved "
            "(regions=%s)",
            saved_count,
        )

        logger.info(
            "===== Noise Pipeline Finished ====="
        )