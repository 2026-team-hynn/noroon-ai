from collections import defaultdict
from datetime import datetime

from sqlalchemy.orm import Session

from app.batch.ingest.load_region_mapping import (
    get_region_mapping_for_district,
    load_region_mapping,
)

from app.core.constants.dataset import (
    DatasetCode,
)

from app.core.constants.metric import (
    MetricKey,
)

from app.repositories.raw_dataset_repository import (
    RawDatasetRepository,
)

from app.services.collectors.population_collector import (
    PopulationCollector,
)

from app.services.population_cleaned_dataset_service import (
    PopulationCleanedDatasetService,
)

from app.utils.logger import (
    get_logger,
)


logger = get_logger(__name__)


class PopulationPipeline:
    DATASET_CODE = DatasetCode.POPULATION

    RAW_METRIC_KEY = "population_raw"

    REQUIRED_REG_SE_CDS = ("1", "2", "4")

    @classmethod
    def run(
        cls,
        db: Session,
        stats_ym: str,
        admm_codes: list[str],
    ) -> None:
        logger.info("===== Population Pipeline Started =====")

        collected_rows = cls._load_raw_data(
            db=db,
            stats_ym=stats_ym,
            admm_codes=admm_codes,
        )

        logger.info(
            "Population raw rows=%s",
            len(collected_rows),
        )

        cls._build_region_metrics(
            db=db,
            stats_ym=stats_ym,
        )

        db.commit()

        logger.info("===== Population Pipeline Finished =====")

    @classmethod
    def _load_raw_data(
        cls,
        db: Session,
        stats_ym: str,
        admm_codes: list[str],
    ) -> list[dict]:
        cached_rows = RawDatasetRepository.find_by_dataset_and_period(
            db=db,
            dataset_code=cls.DATASET_CODE,
            metric_key=cls.RAW_METRIC_KEY,
            period_key="stats_ym",
            period_value=stats_ym,
        )

        cached_codes_by_reg = defaultdict(set)

        for cached_row in cached_rows:
            payload = cached_row.extra_payload or {}
            reg_se_cd = str(payload.get("REG_SE_CD") or "1").strip()
            admm_cd = str(cached_row.source_region_code or "").strip()
            if admm_cd:
                cached_codes_by_reg[reg_se_cd].add(admm_cd)

        logger.info(
            "Population raw cache (stats_ym=%s total=%s by_registration=%s)",
            stats_ym,
            len(cached_rows),
            {code: len(cached_codes_by_reg[code]) for code in cls.REQUIRED_REG_SE_CDS},
        )

        collector = PopulationCollector()
        rows = []
        target_codes = {str(code).strip() for code in admm_codes if str(code).strip()}

        for reg_se_cd in cls.REQUIRED_REG_SE_CDS:
            missing_codes = sorted(target_codes - cached_codes_by_reg[reg_se_cd])

            if not missing_codes:
                continue

            logger.info(
                "Population API collection required (reg_se_cd=%s codes=%s)",
                reg_se_cd,
                len(missing_codes),
            )
            rows.extend(
                collector.collect(
                    admm_codes=missing_codes,
                    srch_fr_ym=stats_ym,
                    srch_to_ym=stats_ym,
                    reg_se_cd=reg_se_cd,
                )
            )

        logger.info(
            "Population collection completed (rows=%s)",
            len(rows),
        )

        collected_at = datetime.now()

        saved_count = 0

        for row in rows:
            admm_cd = str(
                row.get(
                    "admm_cd",
                    "",
                )
            ).strip()

            if not admm_cd:
                continue

            raw_value = row.get(
                "total",
                0,
            )

            payload = {
                "stats_ym": row.get("stats_ym"),
                "REG_SE_CD": row.get("reg_se_cd"),
                "ADMM_CD": admm_cd,
                "CTPV_NM": row.get("ctpv_nm"),
                "SGG_NM": row.get("sgg_nm"),
                "DONG_NM": row.get("dong_nm"),
                "TONG": row.get("tong"),
                "BAN": row.get("ban"),
                "TOTAL": row.get("total"),
                "MALE": row.get("male"),
                "FEMALE": row.get("female"),
            }

            for age_key in (
                "0_9",
                "10_19",
                "20_29",
                "30_39",
                "40_49",
                "50_59",
                "60_69",
                "70_79",
                "80_89",
                "90_99",
                "100_plus",
            ):
                payload[f"MALE_{age_key}"] = row.get(
                    f"male_{age_key}",
                    0,
                )

                payload[f"FEMALE_{age_key}"] = row.get(
                    f"female_{age_key}",
                    0,
                )

            RawDatasetRepository.save_raw(
                db=db,
                dataset_code=cls.DATASET_CODE,
                source_region_code=admm_cd,
                metric_key=cls.RAW_METRIC_KEY,
                metric_value=raw_value,
                extra_payload=payload,
                collected_at=collected_at,
            )

            saved_count += 1

        db.commit()

        logger.info(
            "Population raw data saved (rows=%s)",
            saved_count,
        )

        return rows

    @classmethod
    def _build_region_metrics(
        cls,
        db: Session,
        stats_ym: str,
    ) -> None:
        raw_rows = RawDatasetRepository.find_by_dataset_and_period(
            db=db,
            dataset_code=cls.DATASET_CODE,
            metric_key=cls.RAW_METRIC_KEY,
            period_key="stats_ym",
            period_value=stats_ym,
        )

        logger.info(
            "Population raw data loaded (rows=%s)",
            len(raw_rows),
        )

        region_mapping = load_region_mapping()

        region_metric_rows = defaultdict(lambda: defaultdict(float))

        mapped_count = 0
        failed_count = 0

        raw_payloads_by_admm: dict[str, dict[str, dict]] = defaultdict(dict)

        for raw_row in raw_rows:
            admm_cd = str(raw_row.source_region_code or "").strip()
            if not admm_cd:
                continue

            payload = raw_row.extra_payload or {}
            reg_se_cd = str(payload.get("REG_SE_CD") or "1").strip()
            if reg_se_cd in cls.REQUIRED_REG_SE_CDS:
                raw_payloads_by_admm[admm_cd][reg_se_cd] = payload

        for admm_cd, payloads_by_reg in raw_payloads_by_admm.items():
            payload = payloads_by_reg.get("1")
            if payload is None:
                logger.warning(
                    "Population total record is missing (ADMM_CD=%s)",
                    admm_cd,
                )
                failed_count += 1
                continue

            district_row = {
                "DONG_ID": admm_cd,
                "DONG_NM": payload.get("DONG_NM"),
                "CGG_NM": payload.get("SGG_NM"),
                "CTPV_NM": payload.get("CTPV_NM"),
            }

            try:
                mapping = get_region_mapping_for_district(
                    region_mapping,
                    district_row,
                )

            except KeyError as e:
                logger.warning(
                    "Population region mapping failed (ADMM_CD=%s): %s",
                    admm_cd,
                    e,
                )

                failed_count += 1
                continue

            region_codes = mapping.get(
                "region_codes",
                [],
            )

            if not region_codes:
                failed_count += 1
                continue

            region_count = len(region_codes)

            metrics = cls._build_metrics(
                payload=payload,
                resident_payload=payloads_by_reg.get("2"),
                overseas_payload=payloads_by_reg.get("4"),
            )

            for region_code in region_codes:
                for (
                    metric_key,
                    metric_value,
                ) in metrics.items():
                    region_metric_rows[region_code][metric_key] += (
                        metric_value / region_count
                    )

            mapped_count += 1

        saved_region_count = 0

        for (
            region_code,
            metrics,
        ) in region_metric_rows.items():
            if not metrics:
                continue

            cls._recalculate_ratios(metrics)

            PopulationCleanedDatasetService.save_region_metrics(
                db=db,
                region_code=region_code,
                metrics=dict(metrics),
                data_version=stats_ym,
            )

            saved_region_count += 1

        logger.info(
            "Population metrics saved "
            "(mapped=%s saved_regions=%s "
            "failed=%s stats_ym=%s)",
            mapped_count,
            saved_region_count,
            failed_count,
            stats_ym,
        )

    @staticmethod
    def _recalculate_ratios(metrics: dict[str, float]) -> None:
        total = metrics.get(MetricKey.POPULATION_TOTAL, 0.0)
        if total <= 0:
            return

        grouped_ages = {
            MetricKey.POPULATION_AGE_UNDER_20_RATIO: (
                MetricKey.POPULATION_AGE_00_09,
                MetricKey.POPULATION_AGE_10_19,
            ),
            MetricKey.POPULATION_AGE_20_39_RATIO: (
                MetricKey.POPULATION_AGE_20_29,
                MetricKey.POPULATION_AGE_30_39,
            ),
            MetricKey.POPULATION_AGE_40_59_RATIO: (
                MetricKey.POPULATION_AGE_40_49,
                MetricKey.POPULATION_AGE_50_59,
            ),
            MetricKey.POPULATION_AGE_60_79_RATIO: (
                MetricKey.POPULATION_AGE_60_69,
                MetricKey.POPULATION_AGE_70_79,
            ),
            MetricKey.POPULATION_AGE_80_PLUS_RATIO: (
                MetricKey.POPULATION_AGE_80_89,
                MetricKey.POPULATION_AGE_90_99,
                MetricKey.POPULATION_AGE_100_PLUS,
            ),
        }

        for ratio_key, source_keys in grouped_ages.items():
            metrics[ratio_key] = (
                sum(metrics.get(key, 0.0) for key in source_keys) / total * 100
            )

        domestic = metrics.get(MetricKey.POPULATION_DOMESTIC)
        foreign = metrics.get(MetricKey.POPULATION_FOREIGN)
        if domestic is not None and foreign is not None:
            metrics[MetricKey.POPULATION_DOMESTIC_RATIO] = domestic / total * 100
            metrics[MetricKey.POPULATION_FOREIGN_RATIO] = foreign / total * 100

    @staticmethod
    def _build_metrics(
        payload: dict,
        resident_payload: dict | None = None,
        overseas_payload: dict | None = None,
    ) -> dict[str, float]:
        metrics = {
            MetricKey.POPULATION_TOTAL: (
                float(
                    payload.get(
                        "TOTAL",
                        0,
                    )
                    or 0
                )
            ),
            MetricKey.POPULATION_MALE: (
                float(
                    payload.get(
                        "MALE",
                        0,
                    )
                    or 0
                )
            ),
            MetricKey.POPULATION_FEMALE: (
                float(
                    payload.get(
                        "FEMALE",
                        0,
                    )
                    or 0
                )
            ),
        }

        age_keys = [
            (
                "0_9",
                MetricKey.POPULATION_AGE_00_09,
            ),
            (
                "10_19",
                MetricKey.POPULATION_AGE_10_19,
            ),
            (
                "20_29",
                MetricKey.POPULATION_AGE_20_29,
            ),
            (
                "30_39",
                MetricKey.POPULATION_AGE_30_39,
            ),
            (
                "40_49",
                MetricKey.POPULATION_AGE_40_49,
            ),
            (
                "50_59",
                MetricKey.POPULATION_AGE_50_59,
            ),
            (
                "60_69",
                MetricKey.POPULATION_AGE_60_69,
            ),
            (
                "70_79",
                MetricKey.POPULATION_AGE_70_79,
            ),
            (
                "80_89",
                MetricKey.POPULATION_AGE_80_89,
            ),
            (
                "90_99",
                MetricKey.POPULATION_AGE_90_99,
            ),
            (
                "100_plus",
                MetricKey.POPULATION_AGE_100_PLUS,
            ),
        ]

        for (
            age_key,
            metric_key,
        ) in age_keys:
            male = float(
                payload.get(
                    f"MALE_{age_key}",
                    0,
                )
                or 0
            )

            female = float(
                payload.get(
                    f"FEMALE_{age_key}",
                    0,
                )
                or 0
            )

            metrics[metric_key] = male + female

        total = metrics[MetricKey.POPULATION_TOTAL]

        grouped_ages = {
            MetricKey.POPULATION_AGE_UNDER_20_RATIO: (
                MetricKey.POPULATION_AGE_00_09,
                MetricKey.POPULATION_AGE_10_19,
            ),
            MetricKey.POPULATION_AGE_20_39_RATIO: (
                MetricKey.POPULATION_AGE_20_29,
                MetricKey.POPULATION_AGE_30_39,
            ),
            MetricKey.POPULATION_AGE_40_59_RATIO: (
                MetricKey.POPULATION_AGE_40_49,
                MetricKey.POPULATION_AGE_50_59,
            ),
            MetricKey.POPULATION_AGE_60_79_RATIO: (
                MetricKey.POPULATION_AGE_60_69,
                MetricKey.POPULATION_AGE_70_79,
            ),
            MetricKey.POPULATION_AGE_80_PLUS_RATIO: (
                MetricKey.POPULATION_AGE_80_89,
                MetricKey.POPULATION_AGE_90_99,
                MetricKey.POPULATION_AGE_100_PLUS,
            ),
        }

        if total > 0:
            for ratio_key, source_keys in grouped_ages.items():
                metrics[ratio_key] = (
                    sum(metrics[key] for key in source_keys) / total * 100
                )

        if resident_payload is not None and overseas_payload is not None:
            domestic = float(resident_payload.get("TOTAL", 0) or 0) + float(
                overseas_payload.get("TOTAL", 0) or 0
            )
            foreign = max(total - domestic, 0.0)

            metrics[MetricKey.POPULATION_DOMESTIC] = domestic
            metrics[MetricKey.POPULATION_FOREIGN] = foreign

            if total > 0:
                metrics[MetricKey.POPULATION_DOMESTIC_RATIO] = domestic / total * 100
                metrics[MetricKey.POPULATION_FOREIGN_RATIO] = foreign / total * 100

        return metrics
