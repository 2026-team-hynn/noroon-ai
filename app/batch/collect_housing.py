from app.services.collectors.housing_collector import (
    HousingCollector,
)


def main() -> None:
    collector = HousingCollector()

    result = collector.collect_officetel(
        year=2025,
    )

    print(
        f"collect success: {len(str(result))}"
    )


if __name__ == "__main__":
    main()