from app.core.database import SessionLocal
from app.services.collectors.housing_collector import (
    HousingCollector,
)
from app.utils.region_mapper import (
    RegionMapper,
)


def main() -> None:
    collector = HousingCollector()

    officetel = collector.collect_officetel(
        lawd_cd="11110",
        deal_ymd="202507",
    )

    rowhouse = collector.collect_rowhouse(
        lawd_cd="11110",
        deal_ymd="202507",
    )

    apartment = collector.collect_apartment(
        lawd_cd="11110",
        deal_ymd="202507",
    )

    housing_rows = (
        officetel
        + rowhouse
        + apartment
    )

    db = SessionLocal()

    mapped_count = 0
    failed_count = 0

    try:
        for row in housing_rows:
            if row["deal_year"] != "2025":
                continue

            region_code = (
                RegionMapper.find_region_code(
                    db=db,
                    sigungu_code=row["sgg_cd"],
                    region_name=row["umd_nm"],
                )
            )

            if region_code is None:
                failed_count += 1
                continue

            row["region_code"] = region_code

            mapped_count += 1

        print(
            f"total={len(housing_rows)}"
        )

        print(
            f"mapped={mapped_count}"
        )

        print(
            f"failed={failed_count}"
        )

    finally:
        db.close()


if __name__ == "__main__":
    main()