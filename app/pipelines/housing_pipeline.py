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
from app.services.housing_raw_dataset_service import (
    HousingRawDatasetService,
)
from app.services.housing_report import (
    HousingReport,
)
from app.utils.logger import get_logger
from app.utils.region_mapper import (
    RegionMapper,
)
from app.core.constants.housing import (
    HousingType,
)
from app.core.config import (
    settings,
)
from app.core.constants.region import (
    RegionConstant,
)


logger = get_logger(__name__)


class HousingPipeline:

    HOUSING_TYPES = (
        HousingType.OFFICETEL,
        HousingType.ROWHOUSE,
        HousingType.APARTMENT,
    )

    @classmethod
    def run(
        cls,
        db: Session,
        deal_ymd: str = settings.HOUSING_DEAL_YMD,
        build_metrics: bool = True,
    ) -> None:

        data_version = deal_ymd[:4]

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
            "data_version=%s",
            data_version,
        )

        logger.info(
            "build_metrics=%s",
            build_metrics,
        )

        logger.info(
            "Housing collection started (%s)",
            deal_ymd,
        )

        for lawd_cd in RegionConstant.SEOUL_SIGUNGU_CODES:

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

        # --------------------------------------------------
        # Raw Housing Data 저장
        # --------------------------------------------------

        raw_saved_count = (
            HousingRawDatasetService.replace_deal_data(
                db=db,
                rows=filtered_rows,
                data_version=data_version,
                deal_ymd=deal_ymd,
            )
        )

        logger.info(
            "Housing raw data saved "
            "(rows=%s data_version=%s deal_ymd=%s)",
            raw_saved_count,
            data_version,
            deal_ymd,
        )

        db.commit()

        # --------------------------------------------------
        # Metric 계산
        #
        # 이력 수집 시에는 build_metrics=False로 실행하여
        # 월별 데이터가 Cleaned Metric을 덮어쓰지 않도록 한다.
        # --------------------------------------------------

        if not build_metrics:

            logger.info(
                "Housing metric build skipped "
                "(raw collection only)"
            )

            logger.info(
                "===== Housing Pipeline Finished ====="
            )

            return

        # --------------------------------------------------
        # 기존 Cleaned Dataset 집계
        # --------------------------------------------------

        region_rows = defaultdict(list)

        for row in filtered_rows:

            region_rows[
                row["region_code"]
            ].append(row)

        region_count = 0

        report_officetel = []
        report_rowhouse = []
        report_apartment = []
        report_average = []

        for (
            region_code,
            rows,
        ) in region_rows.items():

            logger.info(
                "[%s] apartment=%d officetel=%d rowhouse=%d",
                region_code,
                sum(
                    1
                    for row in rows
                    if row["housing_type"]
                    == HousingType.APARTMENT
                ),
                sum(
                    1
                    for row in rows
                    if row["housing_type"]
                    == HousingType.OFFICETEL
                ),
                sum(
                    1
                    for row in rows
                    if row["housing_type"]
                    == HousingType.ROWHOUSE
                ),
            )

            metrics = HousingAggregator.build_metrics(
                rows
            )

            if metrics.get("officetel_mode", 0) > 0:

                report_officetel.append(
                    metrics["officetel_mode"]
                )

            if metrics.get("rowhouse_mode", 0) > 0:

                report_rowhouse.append(
                    metrics["rowhouse_mode"]
                )

            if metrics.get("apartment_mode", 0) > 0:

                report_apartment.append(
                    metrics["apartment_mode"]
                )

            if metrics.get("housing_cost", 0) > 0:

                report_average.append(
                    metrics["housing_cost"]
                )

            logger.info(
                "[%s] metrics=%s",
                region_code,
                metrics,
            )

            HousingCleanedDatasetService.save_region_metrics(
                db=db,
                region_code=region_code,
                metrics=metrics,
            )

            region_count += 1

        db.commit()

        logger.info(
            "Housing metrics saved "
            "(regions=%s)",
            region_count,
        )

        HousingReport.print_summary(
            officetel_mode=(
                sum(report_officetel)
                / len(report_officetel)
                if report_officetel
                else 0
            ),
            rowhouse_mode=(
                sum(report_rowhouse)
                / len(report_rowhouse)
                if report_rowhouse
                else 0
            ),
            apartment_mode=(
                sum(report_apartment)
                / len(report_apartment)
                if report_apartment
                else 0
            ),
            average_cost=(
                sum(report_average)
                / len(report_average)
                if report_average
                else 0
            ),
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
