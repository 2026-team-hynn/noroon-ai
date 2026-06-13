from app.services.collectors.housing_collector import (
    HousingCollector,
)


def main() -> None:
    print("1. start")

    collector = HousingCollector()

    print("2. collector created")

    result = collector.collect_officetel(
        lawd_cd="11110",
        deal_ymd="202407",
    )

    print("3. api finished")

    print(type(result))
    print(result)


if __name__ == "__main__":
    main()