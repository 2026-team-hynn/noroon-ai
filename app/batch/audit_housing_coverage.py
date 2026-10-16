from sqlalchemy import cast, Integer

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.raw_dataset_value import RawDatasetValue
from app.models.region import Region


def _covered_region_codes(db, *, jeonse: bool) -> set[str]:
    monthly_rent = cast(
        RawDatasetValue.extra_payload["monthly_rent"].as_string(),
        Integer,
    )
    contract_filter = (
        monthly_rent == 0
        if jeonse
        else monthly_rent >= settings.HOUSING_MIN_MONTHLY_RENT
    )
    rows = (
        db.query(RawDatasetValue.region_code)
        .filter(
            RawDatasetValue.dataset_code == "housing",
            RawDatasetValue.region_code.is_not(None),
            contract_filter,
        )
        .distinct()
        .all()
    )
    return {row[0] for row in rows}


def main() -> None:
    db = SessionLocal()
    try:
        regions = {
            region_code: region_name
            for region_code, region_name in db.query(
                Region.region_code,
                Region.region_name,
            ).filter(Region.sido_code == "11").all()
        }
        jeonse = _covered_region_codes(db, jeonse=True)
        monthly = _covered_region_codes(db, jeonse=False)

        print(f"seoul_region_count={len(regions)}")
        for label, covered in (("jeonse", jeonse), ("monthly", monthly)):
            missing = sorted(set(regions) - covered)
            print(f"{label}_covered={len(covered)}")
            print(f"{label}_null={len(missing)}")
            print(
                f"{label}_null_regions="
                + ", ".join(f"{code}:{regions[code]}" for code in missing)
            )
    finally:
        db.close()


if __name__ == "__main__":
    main()
