from sqlalchemy import text

from app.core.database import SessionLocal


DATASETS = [
    {
        "dataset_code": "housing",
        "dataset_name": "주거비",
        "category_key": "housing",
        "source_org": "국토교통부",
        "source_type": "open_api",
        "origin_unit": "krw",
        "refresh_cycle": "monthly",
    },
    {
        "dataset_code": "noise",
        "dataset_name": "생활소음민원",
        "category_key": "noise",
        "source_org": "서울열린데이터광장",
        "source_type": "csv",
        "origin_unit": "count",
        "refresh_cycle": "yearly",
    },
    {
        "dataset_code": "safety",
        "dataset_name": "안전",
        "category_key": "safety",
        "source_org": "서울열린데이터광장",
        "source_type": "csv",
        "origin_unit": "count",
        "refresh_cycle": "yearly",
    },
    {
        "dataset_code": "commercial",
        "dataset_name": "상권",
        "category_key": "commercial",
        "source_org": "소상공인시장진흥공단",
        "source_type": "csv",
        "origin_unit": "count",
        "refresh_cycle": "monthly",
    },
    {
        "dataset_code": "population",
        "dataset_name": "인구",
        "category_key": "population",
        "source_org": "행정안전부",
        "source_type": "csv",
        "origin_unit": "ratio",
        "refresh_cycle": "monthly",
    },
]


def main():

    db = SessionLocal()

    try:

        for dataset in DATASETS:

            exists = db.execute(
                text(
                    """
                    SELECT dataset_code
                    FROM dataset_catalog
                    WHERE dataset_code=:dataset_code
                    """
                ),
                {
                    "dataset_code": dataset["dataset_code"],
                },
            ).fetchone()

            if exists:
                print(
                    f"SKIP : {dataset['dataset_code']}"
                )
                continue

            db.execute(
                text(
                    """
                    INSERT INTO dataset_catalog
                    (
                        dataset_code,
                        dataset_name,
                        category_key,
                        source_org,
                        source_type,
                        origin_unit,
                        refresh_cycle,
                        is_active
                    )
                    VALUES
                    (
                        :dataset_code,
                        :dataset_name,
                        :category_key,
                        :source_org,
                        :source_type,
                        :origin_unit,
                        :refresh_cycle,
                        TRUE
                    )
                    """
                ),
                dataset,
            )

            print(
                f"INSERT : {dataset['dataset_code']}"
            )

        db.commit()

        print("DONE")

    finally:

        db.close()


if __name__ == "__main__":
    main()