from app.services.collectors.housing_collector import (
    HousingCollector,
)


def main() -> None:
    collector = HousingCollector()

    result = collector.collect_officetel(
        lawd_cd="11110",
        deal_ymd="202407",
    )

    print(
        f"count={len(result)}"
    )

    if result:
        print(
            result[0]
        )


if __name__ == "__main__":
    main()