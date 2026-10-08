from app.core.database import SessionLocal
from app.models.dataset_catalog import DatasetCatalog


DATASETS = [
    DatasetCatalog(
        dataset_code="housing",
        dataset_name="주거비",
        category_key="housing",
        source_org="MOLIT",
        source_type="open_api",
        origin_unit="KRW",
        refresh_cycle="monthly",
    ),
    DatasetCatalog(
        dataset_code="noise",
        dataset_name="생활소음민원",
        category_key="noise",
        source_org="Seoul Open Data",
        source_type="csv",
        origin_unit="count",
        refresh_cycle="yearly",
    ),
    DatasetCatalog(
        dataset_code="safety",
        dataset_name="안전",
        category_key="safety",
        source_org="Seoul Open Data",
        source_type="csv",
        origin_unit="count",
        refresh_cycle="yearly",
    ),
    DatasetCatalog(
        dataset_code="commercial",
        dataset_name="상권",
        category_key="commercial",
        source_org="SEMAS",
        source_type="csv",
        origin_unit="count",
        refresh_cycle="monthly",
    ),
    DatasetCatalog(
        dataset_code="population",
        dataset_name="인구",
        category_key="population",
        source_org="MOIS",
        source_type="csv",
        origin_unit="ratio",
        refresh_cycle="monthly",
    ),
    DatasetCatalog(
        dataset_code="living",
        dataset_name="생활",
        category_key="living",
        source_org="MOIS / Seoul Open Data",
        source_type="open_api",
        origin_unit="count",
        refresh_cycle="yearly",
    ),

    DatasetCatalog(
        dataset_code="area",
        dataset_name="법정동 추정면적",
        category_key="area",
        source_org="Seoul Open Data",
        source_type="csv",
        origin_unit="km2",
        refresh_cycle="yearly",
    ),
    DatasetCatalog(
        dataset_code="subway",
        dataset_name="지하철 접근성",
        category_key="traffic",
        source_org="Seoul Open Data / BE snapshot",
        source_type="json_snapshot",
        origin_unit="score",
        refresh_cycle="snapshot",
    ),

]


def main():
    db = SessionLocal()

    try:
        for dataset in DATASETS:
            exists = (
                db.query(DatasetCatalog)
                .filter(
                    DatasetCatalog.dataset_code
                    == dataset.dataset_code
                )
                .first()
            )

            if exists:
                print(
                    f"SKIP : {dataset.dataset_code}"
                )
                continue

            db.add(dataset)

            print(
                f"INSERT : {dataset.dataset_code}"
            )

        db.commit()

        print(
            "DONE"
        )

    finally:
        db.close()


if __name__ == "__main__":
    main()
