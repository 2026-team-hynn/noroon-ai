from collections import defaultdict

from sqlalchemy.orm import Session

from app.services.collectors.housing_collector import (
    HousingCollector,
)
from app.services.housing_aggregator import (
    HousingAggregator,
)
from app.services.housing_cleaned_dataset_service import (
    HousingCleanedDatasetService,
)
from app.services.housing_report import (
    HousingReport,
)
from app.utils.logger import get_logger
from app.utils.region_mapper import (
    RegionMapper,
)
from app.core.constants.metric import (
    MetricKey,
)
from app.core.constants.housing import (
    HousingType,
)

logger = get_logger(__name__)


class HousingPipeline:

    SEOUL_SIGUNGU_CODES = [
        "11110",
        "11140",
        "11170",
        "11200",
        "11215",
        "11230",
        "11260",
        "11290",
        "11305",
        "11320",
        "11350",
        "11380",
        "11410",
        "11440",
        "11470",
        "11500",
        "11530",
        "11545",
        "11560",
        "11590",
        "11620",
        "11650",
        "11680",
        "11710",
        "11740",
    ]

    HOUSING_TYPES = (
        HousingType.OFFICETEL,
        HousingType.ROWHOUSE,
        HousingType.APARTMENT,
    )

    @classmethod
    def run(
        cls,
        db: Session,
        deal_ymd: str = "202507",
    ) -> None:

        collector = HousingCollector()

        housing_rows = []

        logger.info(
            "===== Housing Pipeline Started ====="
        )

        logger.info(
            "deal_ymd=%s",
            deal_ymd,
        )

        logger.info(
            "Housing collection started (%s)",
            deal_ymd,
        )

        for lawd_cd in cls.SEOUL_SIGUNGU_CODES:

            logger.info(
                "Collecting LAWD_CD=%s",
                lawd_cd,
            )

            for housing_type in cls.HOUSING_TYPES:

                housing_rows.extend(
                    collector.collect(
                        housing_type=housing_type,
                        lawd_cd=lawd_cd,
                        deal_ymd=deal_ymd,
                    )
                )

        mapped_count = 0
        failed_count = 0

        filtered_rows = []

        for row in housing_rows:

            if row["deal_year"] != deal_ymd[:4]:
                continue

            region_code = RegionMapper.find_region_code(
                db=db,
                sigungu_code=row["sgg_cd"],
                region_name=row["umd_nm"],
            )

            if region_code is None:
                failed_count += 1
                continue

            row["region_code"] = region_code

            filtered_rows.append(row)

            mapped_count += 1
        
        logger.info(
            "Region mapping completed "
            "(mapped=%s failed=%s)",
            mapped_count,
            failed_count,
        )
            
        region_rows = defaultdict(list)

        for row in filtered_rows:

            region_rows[
                row["region_code"]
            ].append(
                row
            )

        region_count = 0

        for (
            region_code,
            rows,
        ) in region_rows.items():

            metrics = HousingAggregator.build_metrics(
                rows
            )

            HousingCleanedDatasetService.save_region_metrics(
                db=db,
                region_code=region_code,
                officetel_mode=metrics[
                    MetricKey.OFFICETEL_MODE
                ],
                rowhouse_mode=metrics[
                    MetricKey.ROWHOUSE_MODE
                ],
                apartment_mode=metrics[
                    MetricKey.APARTMENT_MODE
                ],
                housing_cost=metrics[
                    MetricKey.HOUSING_COST
                ],
            )

            region_count += 1

        db.commit()
        logger.info(
            "Housing metrics saved "
            "(regions=%s)",
            region_count,
        )

        HousingReport.print_summary(
            officetel_mode=0,
            rowhouse_mode=0,
            apartment_mode=0,
            average_cost=0,
            mapped_count=mapped_count,
            failed_count=failed_count,
        )

        logger.info(
            "Saved region count=%s",
            region_count,
        )

        logger.info(
            "===== Housing Pipeline Finished ====="
        )