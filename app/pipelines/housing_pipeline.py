from sqlalchemy.orm import Session

from app.services.collectors.housing_collector import (
    HousingCollector,
)
from app.services.housing_raw_dataset_service import (
    HousingRawDatasetService,
)
from app.utils.logger import get_logger
from app.core.constants.housing import (
    HousingType,
)
from app.core.config import (
    settings,
)
from app.core.constants.region import (
    RegionConstant,
)
from app.models.region import Region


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
        build_metrics: bool = False,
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

        region_code_by_name = {
            (sigungu_code, region_name): region_code
            for region_code, sigungu_code, region_name in db.query(
                Region.region_code,
                Region.sigungu_code,
                Region.region_name,
            ).filter(Region.sido_code == "11").all()
        }

        for row in housing_rows:

            if row["deal_year"] != deal_ymd[:4]:
                continue

            region_code = region_code_by_name.get(
                (row["sgg_cd"], row["umd_nm"])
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

        if build_metrics:
            logger.warning(
                "build_metrics is handled by app.batch.build_housing_metrics"
            )
        logger.info(
            "===== Housing Pipeline Finished ====="
        )
