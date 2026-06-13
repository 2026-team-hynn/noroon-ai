from app.services.collectors.housing_collector import (
    HousingCollector,
)


def main() -> None:
    collector = HousingCollector()

    officetel = collector.collect_officetel(
        lawd_cd="11110",
        deal_ymd="202407",
    )

    print(
        f"officetel={len(officetel)}"
    )

    rowhouse = collector.collect_rowhouse(
        lawd_cd="11110",
        deal_ymd="202407",
    )

    print(
        f"rowhouse={len(rowhouse)}"
    )

    apartment = collector.collect_apartment(
        lawd_cd="11110",
        deal_ymd="202407",
    )

    print(
        f"apartment={len(apartment)}"
    )


if __name__ == "__main__":
    main()