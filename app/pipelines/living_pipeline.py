from collections import defaultdict

from datetime import datetime

from sqlalchemy.orm import Session


from app.core.constants.dataset import (
    DatasetCode,
)

from app.repositories.raw_dataset_repository import (
    RawDatasetRepository,
)


from app.services.collectors.highschool_collector import (
    HighschoolCollector,
)
from app.services.highschool_aggregator import (
    HighschoolAggregator,
)

from app.services.collectors.middleschool_collector import (
    MiddleschoolCollector,
)
from app.services.middleschool_aggregator import (
    MiddleschoolAggregator,
)

from app.services.collectors.elementaryschool_collector import (
    ElementaryschoolCollector,
)
from app.services.elementaryschool_aggregator import (
    ElementaryschoolAggregator,
)

from app.services.collectors.bus_passenger_collector import (
    BusPassengerCollector,
)
from app.services.bus_passenger_aggregator import (
    BusPassengerAggregator,
)


from app.services.living_cleaned_dataset_service import (
    LivingCleanedDatasetService,
)


from app.utils.logger import (
    get_logger,
)

from app.utils.region_mapper import (
    RegionMapper,
)


logger = get_logger(__name__)


class LivingPipeline:

    DATASET_CODE = DatasetCode.LIVING

    HIGH_SCHOOL_RAW_METRIC_KEY = "highschool_raw"

    # 현재 API에서 제공되는 고등학교 데이터 기준 연도
    HIGH_SCHOOL_DATA_YEAR = "2018"


    @classmethod
    def run(
        cls,
        db: Session,
    ) -> None:

        logger.info(
            "===== Living Pipeline Started ====="
        )


        # --------------------------------------------------
        # 1. 고등학교
        #
        # Raw Cache 사용
        # --------------------------------------------------

        highschool_rows = (
            cls._load_highschool_rows(
                db=db,
            )
        )

        cls.process_metrics(
            db=db,
            metric_name="Highschool",
            rows=highschool_rows,
            aggregator=HighschoolAggregator,
        )


        # --------------------------------------------------
        # 2. 중학교
        #
        # 현재 기존 방식 유지
        # --------------------------------------------------

        cls.process_metrics(
            db=db,
            metric_name="Middleschool",
            rows=MiddleschoolCollector().collect(),
            aggregator=MiddleschoolAggregator,
        )


        # --------------------------------------------------
        # 3. 초등학교
        #
        # 현재 기존 방식 유지
        # --------------------------------------------------

        cls.process_metrics(
            db=db,
            metric_name="Elementaryschool",
            rows=ElementaryschoolCollector().collect(),
            aggregator=ElementaryschoolAggregator,
        )


        # --------------------------------------------------
        # 4. 버스 승객
        #
        # 현재 기존 방식 유지
        # --------------------------------------------------

        cls.process_metrics(
            db=db,
            metric_name="BusPassenger",
            rows=BusPassengerCollector().collect(),
            aggregator=BusPassengerAggregator,
        )


        # --------------------------------------------------
        # 5. Commit
        # --------------------------------------------------

        db.commit()


        logger.info(
            "===== Living Pipeline Finished ====="
        )


    @classmethod
    def _load_highschool_rows(
        cls,
        db: Session,
    ) -> list[dict]:

        current_year = (
            cls.HIGH_SCHOOL_DATA_YEAR
        )


        # --------------------------------------------------
        # 1. Raw Cache 확인
        # --------------------------------------------------

        raw_count = (
            RawDatasetRepository.count_by_dataset_and_period(
                db=db,
                dataset_code=cls.DATASET_CODE,
                metric_key=cls.HIGH_SCHOOL_RAW_METRIC_KEY,
                period_key="YEAR",
                period_value=current_year,
            )
        )


        logger.info(
            "Highschool raw cache "
            "(year=%s count=%s)",
            current_year,
            raw_count,
        )


        # --------------------------------------------------
        # 2. Cache가 없으면 API 호출
        # --------------------------------------------------

        if raw_count == 0:

            logger.info(
                "Highschool raw cache missing. "
                "Starting Highschool API collection."
            )


            collector = HighschoolCollector()


            collected_rows = (
                collector.collect(
                    target_year=int(
                        current_year
                    )
                )
            )


            logger.info(
                "Highschool API collection completed "
                "(rows=%s)",
                len(collected_rows),
            )


            collected_at = datetime.now()

            saved_count = 0


            for row in collected_rows:

                admin_code = str(
                    row.get(
                        "admin_code",
                        "",
                    )
                ).strip()


                year = str(
                    row.get(
                        "year",
                        "",
                    )
                ).strip()


                if not admin_code:
                    continue


                if not year:
                    continue


                highschool_count = row.get(
                    "highschool_count"
                )


                payload = {
                    "YEAR": year,
                    "DONG_CD": admin_code,
                    "HIGHSCHOOL_COUNT": (
                        highschool_count
                    ),
                }


                RawDatasetRepository.save_raw_with_period(
                    db=db,
                    dataset_code=cls.DATASET_CODE,
                    source_region_code=admin_code,
                    metric_key=cls.HIGH_SCHOOL_RAW_METRIC_KEY,
                    metric_value=highschool_count,
                    extra_payload=payload,
                    period_key="YEAR",
                    period_value=year,
                    collected_at=collected_at,
                )


                saved_count += 1


            db.commit()


            logger.info(
                "Highschool raw data saved "
                "(rows=%s)",
                saved_count,
            )


        else:

            logger.info(
                "Highschool raw cache exists. "
                "Highschool API call skipped."
            )


        # --------------------------------------------------
        # 3. Raw DB에서 데이터 조회
        # --------------------------------------------------

        raw_rows = (
            RawDatasetRepository.find_by_dataset_and_period(
                db=db,
                dataset_code=cls.DATASET_CODE,
                metric_key=cls.HIGH_SCHOOL_RAW_METRIC_KEY,
                period_key="YEAR",
                period_value=current_year,
            )
        )


        logger.info(
            "Highschool raw data loaded from DB "
            "(rows=%s)",
            len(raw_rows),
        )


        # --------------------------------------------------
        # 4. Raw → Pipeline 입력 형태 변환
        # --------------------------------------------------

        rows = []


        for raw_row in raw_rows:

            payload = (
                raw_row.extra_payload
                or {}
            )


            admin_code = str(
                raw_row.source_region_code
                or payload.get(
                    "DONG_CD",
                    "",
                )
            ).strip()


            year = str(
                payload.get(
                    "YEAR",
                    current_year,
                )
            ).strip()


            highschool_count = (
                raw_row.metric_value
            )


            if not admin_code:
                continue


            if highschool_count is None:

                highschool_count = payload.get(
                    "HIGHSCHOOL_COUNT"
                )


            if highschool_count is None:
                continue


            try:

                highschool_count = float(
                    highschool_count
                )

            except (
                TypeError,
                ValueError,
            ):

                continue


            rows.append(
                {
                    "admin_code": admin_code,
                    "year": int(year),
                    "highschool_count": highschool_count,
                }
            )


        logger.info(
            "Highschool rows prepared from Raw "
            "(rows=%s)",
            len(rows),
        )


        return rows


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


        # --------------------------------------------------
        # 법정동 매핑
        # --------------------------------------------------

        for row in rows:

            admin_code = str(
                row.get(
                    "admin_code",
                    "",
                )
            ).strip()


            if not admin_code:

                failed_count += 1

                continue


            region_code = (
                RegionMapper.find_region_code_by_legal_dong_code(
                    db=db,
                    legal_dong_code=admin_code,
                )
            )


            if region_code is None:

                failed_count += 1

                logger.warning(
                    "%s region mapping failed "
                    "(admin_code=%s)",
                    metric_name,
                    admin_code,
                )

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


        # --------------------------------------------------
        # 법정동별 Metric 생성 및 저장
        # --------------------------------------------------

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


            LivingCleanedDatasetService.save_region_metrics(
                db=db,
                region_code=region_code,
                metrics=metrics,
            )


            saved_count += 1


        logger.info(
            "%s metrics saved "
            "(regions=%s)",
            metric_name,
            saved_count,
        )