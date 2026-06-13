from app.services.collectors.housing_collector import (
    HousingCollector,
)


def main() -> None:
    collector = HousingCollector()

    rowhouse = collector.collect_rowhouse(
        lawd_cd="11110",
        deal_ymd="202407",
    )

    print(
        f"rowhouse={len(rowhouse)}"
    )

    if rowhouse:
        print(rowhouse[0])


if __name__ == "__main__":
    main()