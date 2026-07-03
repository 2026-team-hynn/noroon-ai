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
from app.utils.region_mapper import (
    RegionMapper,
)


class HousingPipeline:
    @staticmethod
    def run(
        db: Session,
    ) -> None:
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

        mapped_count = 0
        failed_count = 0

        filtered_rows = []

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

            filtered_rows.append(
                row
            )

            mapped_count += 1

        region_rows = defaultdict(
            list
        )

        for row in filtered_rows:
            region_rows[
                row["region_code"]
            ].append(
                row
            )

        region_count = 0

        for (
            region_code,
            rows,
        ) in region_rows.items():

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

        print(
            f"saved_region_count={region_count}"
        )