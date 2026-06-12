from app.services.collectors.housing_collector import (
    HousingCollector,
)


def main() -> None:
    collector = HousingCollector()

    sample_items = [
        {
            "umdNm": "숭인동",
            "deposit": "100000000",
            "monthlyRent": "0",
            "contractTerm": "2025~2027",
        },
        {
            "umdNm": "숭인동",
            "deposit": "10000000",
            "monthlyRent": "500000",
            "contractTerm": "2025~2027",
        },
    ]

    transformed = (
        collector.transform_items(
            sample_items,
        )
    )

    print(transformed)


if __name__ == "__main__":
    main()