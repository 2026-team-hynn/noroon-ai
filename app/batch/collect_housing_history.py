from datetime import datetime

from app.core.config import settings
from app.core.database import SessionLocal
from app.repositories.raw_dataset_repository import RawDatasetRepository
from app.pipelines.housing_pipeline import HousingPipeline


HISTORY_MONTHS = 60


def build_month_range(end_ymd: str, months: int = HISTORY_MONTHS) -> tuple[str, ...]:
    end = datetime.strptime(end_ymd, "%Y%m")
    end_index = end.year * 12 + end.month - 1
    return tuple(
        f"{month_index // 12:04d}{month_index % 12 + 1:02d}"
        for month_index in range(end_index - months + 1, end_index + 1)
    )


def main() -> None:
    target_months = build_month_range(settings.HOUSING_DEAL_YMD)
    lookup_db = SessionLocal()
    try:
        existing_months = RawDatasetRepository.find_housing_deal_ymds(lookup_db)
    finally:
        lookup_db.close()

    missing_months = tuple(
        deal_ymd for deal_ymd in target_months
        if deal_ymd not in existing_months
    )
    print(
        f"target={target_months[0]}~{target_months[-1]} "
        f"existing={len(set(target_months) & existing_months)} "
        f"missing={len(missing_months)}"
    )

    for index, deal_ymd in enumerate(missing_months, start=1):

        print(
            f"===== Housing History: {deal_ymd} "
            f"({index}/{len(missing_months)}) ====="
        )

        db = SessionLocal()

        try:

            HousingPipeline.run(
                db=db,
                deal_ymd=deal_ymd,
                build_metrics=False,
            )

        finally:

            db.close()


if __name__ == "__main__":
    main()
