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

logger = get_logger(__name__)


class HousingPipeline:
    SEOUL_SIGUNGU_CODES = [
        "11110",  # 종로구
        "11140",  # 중구
        "11170",  # 용산구
        "11200",  # 성동구
        "11215",  # 광진구
        "11230",  # 동대문구
        "11260",  # 중랑구
        "11290",  # 성북구
        "11305",  # 강북구
        "11320",  # 도봉구
        "11350",  # 노원구
        "11380",  # 은평구
        "11410",  # 서대문구
        "11440",  # 마포구
        "11470",  # 양천구
        "11500",  # 강서구
        "11530",  # 구로구
        "11545",  # 금천구
        "11560",  # 영등포구
        "11590",  # 동작구
        "11620",  # 관악구
        "11650",  # 서초구
        "11680",  # 강남구
        "11710",  # 송파구
        "11740",  # 강동구
    ]

    @classmethod
    def run(
        cls,
        db: Session,
        deal_ymd: str = "202507",
    ) -> None:

        collector = HousingCollector()

        housing_rows = []

        logger.info(
            "Housing collection started (%s)",
            deal_ymd,
        )

        for lawd_cd in cls.SEOUL_SIGUNGU_CODES:

            logger.info(
                "Collecting LAWD_CD=%s",
                lawd_cd,
            )

            housing_rows.extend(
                collector.collect_officetel(
                    lawd_cd=lawd_cd,
                    deal_ymd=deal_ymd,
                )
            )

            housing_rows.extend(
                collector.collect_rowhouse(
                    lawd_cd=lawd_cd,
                    deal_ymd=deal_ymd,
                )
            )

            housing_rows.extend(
                collector.collect_apartment(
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

        region_rows = defaultdict(list)

        for row in filtered_rows:
            region_rows[row["region_code"]].append(row)

        region_count = 0

        for region_code, rows in region_rows.items():

            officetel_mode = (
                HousingAggregator.get_mode_monthly_cost(
                    rows,
                    "officetel",
                )
            )

            rowhouse_mode = (
                HousingAggregator.get_mode_monthly_cost(
                    rows,
                    "rowhouse",
                )
            )

            apartment_mode = (
                HousingAggregator.get_mode_monthly_cost(
                    rows,
                    "apartment",
                )
            )

            housing_cost = (
                HousingAggregator.get_average_cost(
                    [
                        officetel_mode,
                        rowhouse_mode,
                        apartment_mode,
                    ]
                )
            )

            HousingCleanedDatasetService.save_region_metrics(
                db=db,
                region_code=region_code,
                officetel_mode=officetel_mode,
                rowhouse_mode=rowhouse_mode,
                apartment_mode=apartment_mode,
                housing_cost=housing_cost,
            )

            region_count += 1

        db.commit()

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