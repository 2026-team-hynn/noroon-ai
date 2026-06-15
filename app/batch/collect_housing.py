from app.core.database import SessionLocal
from app.services.collectors.housing_collector import (
    HousingCollector,
)
from app.services.housing_aggregator import (
    HousingAggregator,
)
from app.services.housing_report import (
    HousingReport,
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
        filtered_rows = []

        for row in housing_rows:
            if row["deal_year"] != "2025":
                continue

            filtered_rows.append(
                row
            )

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

            row["region_code"] = (
                region_code
            )

            mapped_count += 1

        officetel_mode = (
            HousingAggregator.get_mode_monthly_cost(
                filtered_rows,
                "officetel",
            )
        )

        rowhouse_mode = (
            HousingAggregator.get_mode_monthly_cost(
                filtered_rows,
                "rowhouse",
            )
        )

        apartment_mode = (
            HousingAggregator.get_mode_monthly_cost(
                filtered_rows,
                "apartment",
            )
        )

        average_cost = (
            HousingAggregator.get_average_cost(
                [
                    officetel_mode,
                    rowhouse_mode,
                    apartment_mode,
                ]
            )
        )

        HousingReport.print_summary(
            officetel_mode=officetel_mode,
            rowhouse_mode=rowhouse_mode,
            apartment_mode=apartment_mode,
            average_cost=average_cost,
            mapped_count=mapped_count,
            failed_count=failed_count,
        )

    finally:
        db.close()


if __name__ == "__main__":
    main()