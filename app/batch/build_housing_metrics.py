from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import cast, Integer, Numeric, func

from app.core.database import SessionLocal
from app.core.config import settings
from app.core.constants.dataset import DatasetCode
from app.batch.collect_housing_history import build_month_range
from app.repositories.dataset_repository import (
    DatasetRepository,
)
from app.models.raw_dataset_value import RawDatasetValue
from app.services.housing_cleaned_dataset_service import (
    HousingCleanedDatasetService,
)


DEAL_YMDS = build_month_range(settings.HOUSING_DEAL_YMD)

METRIC_VERSION = settings.DATA_VERSION
JEONSE_EOK_DIVISOR = Decimal("10000")


def _to_eok(value: float) -> Decimal:
    return (
        Decimal(str(value)) / JEONSE_EOK_DIVISOR
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _build_mode_by_region(db, value_key: str, *, jeonse: bool):
    monthly_rent = cast(
        RawDatasetValue.extra_payload["monthly_rent"].as_string(),
        Integer,
    )
    value = cast(
        RawDatasetValue.extra_payload[value_key].as_string(),
        Numeric(14, 4),
    )
    contract_filter = (
        monthly_rent == 0
        if jeonse
        else monthly_rent >= settings.HOUSING_MIN_MONTHLY_RENT
    )
    rows = (
        db.query(
            RawDatasetValue.region_code,
            RawDatasetValue.extra_payload["housing_type"].as_string(),
            value.label("value"),
            func.count(RawDatasetValue.id).label("frequency"),
        )
        .filter(
            RawDatasetValue.dataset_code == DatasetCode.HOUSING,
            RawDatasetValue.extra_payload["deal_ymd"].as_string().in_(DEAL_YMDS),
            RawDatasetValue.region_code.is_not(None),
            contract_filter,
            value > 0,
        )
        .group_by(
            RawDatasetValue.region_code,
            RawDatasetValue.extra_payload["housing_type"].as_string(),
            value,
        )
        .all()
    )

    overall_frequencies = {}
    typed_selected = {}
    typed_counts = {}
    for region_code, housing_type, metric_value, frequency in rows:
        candidate = (int(frequency), float(metric_value))
        typed_key = (region_code, housing_type)
        typed_counts[typed_key] = typed_counts.get(typed_key, 0) + candidate[0]
        current = typed_selected.get(typed_key)
        if current is None or candidate[0] > current[0] or (
            candidate[0] == current[0] and candidate[1] < current[1]
        ):
            typed_selected[typed_key] = candidate
        overall_key = (region_code, candidate[1])
        overall_frequencies[overall_key] = (
            overall_frequencies.get(overall_key, 0) + candidate[0]
        )

    overall_selected = {}
    for (region_code, metric_value), frequency in overall_frequencies.items():
        candidate = (frequency, metric_value)
        current = overall_selected.get(region_code)
        if current is None or candidate[0] > current[0] or (
            candidate[0] == current[0] and candidate[1] < current[1]
        ):
            overall_selected[region_code] = candidate
    return (
        {region_code: value for region_code, (_, value) in overall_selected.items()},
        {key: value for key, (_, value) in typed_selected.items()},
        typed_counts,
    )


def main() -> None:

    db = SessionLocal()

    try:

        print(
            "===== Housing Metric Build ====="
        )

        print(
            f"period="
            f"{DEAL_YMDS[0]}"
            f"~"
            f"{DEAL_YMDS[-1]}"
        )

        # DB에서 계약 유형별 최빈값을 먼저 집계해 전체 원천행의
        # ORM 적재를 피한다.
        jeonse_by_region, jeonse_by_type, jeonse_counts = _build_mode_by_region(
            db, "deposit", jeonse=True
        )
        monthly_by_region, monthly_by_type, monthly_counts = _build_mode_by_region(
            db, "monthly_rent", jeonse=False
        )
        region_codes = set(jeonse_by_region) | set(monthly_by_region)
        print(f"region_count={len(region_codes)}")

        # --------------------------------------------------
        # 3. 기존 Housing Metric 삭제
        # --------------------------------------------------

        deleted_count = (
            DatasetRepository
            .delete_metrics_by_dataset_and_version(
                db=db,
                dataset_code=DatasetCode.HOUSING,
                data_version=METRIC_VERSION,
            )
        )

        print(
            f"deleted_metric_count="
            f"{deleted_count}"
        )

        # --------------------------------------------------
        # 4. 5년 기준 전세금/월세 Metric 생성
        # --------------------------------------------------

        saved_region_count = 0
        saved_metric_count = 0

        for region_code in region_codes:
            metrics = {}
            if region_code in jeonse_by_region:
                metrics["housing_jeonse_deposit"] = _to_eok(
                    jeonse_by_region[region_code]
                )
            if region_code in monthly_by_region:
                metrics["housing_monthly_rent"] = monthly_by_region[region_code]
            for housing_type in ("officetel", "rowhouse", "apartment"):
                typed_key = (region_code, housing_type)
                if typed_key in jeonse_by_type:
                    metrics[f"{housing_type}_jeonse_deposit"] = _to_eok(
                        jeonse_by_type[typed_key]
                    )
                    metrics[f"{housing_type}_jeonse_count"] = jeonse_counts[typed_key]
                if typed_key in monthly_by_type:
                    metrics[f"{housing_type}_monthly_rent"] = monthly_by_type[typed_key]
                    metrics[f"{housing_type}_monthly_count"] = monthly_counts[typed_key]

            if not metrics:
                continue

            HousingCleanedDatasetService.save_region_metrics(
                db=db,
                region_code=region_code,
                metrics=metrics,
            )

            saved_region_count += 1
            saved_metric_count += len(
                metrics
            )

        db.commit()

        print(
            "===== Housing Metric Build "
            "Finished ====="
        )

        print(
            f"saved_region_count="
            f"{saved_region_count}"
        )

        print(
            f"saved_metric_count="
            f"{saved_metric_count}"
        )

    except Exception:

        db.rollback()

        raise

    finally:

        db.close()


if __name__ == "__main__":
    main()
