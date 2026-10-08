from app.batch.build_housing_metrics import main as build_housing_metrics
from app.batch.collect_housing_history import main as collect_housing_history


def main() -> None:
    collect_housing_history()
    build_housing_metrics()


if __name__ == "__main__":
    main()
