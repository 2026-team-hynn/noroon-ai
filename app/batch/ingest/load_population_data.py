from app.batch.ingest.load_region_mapping import (
    load_region_mapping,
)

from app.core.database import (
    SessionLocal,
)

from app.pipelines.population_pipeline import (
    PopulationPipeline,
)


def get_seoul_admin_codes() -> list[str]:

    mapping = load_region_mapping()

    admin_codes = {
        str(
            value["admin_code"]
        ).strip()
        for value in mapping.values()
        if value.get("admin_code")
    }

    return sorted(
        admin_codes
    )


def main() -> None:

    stats_ym = "202607"

    admin_codes = (
        get_seoul_admin_codes()
    )

    print(
        "Seoul admin codes=",
        len(admin_codes),
    )

    db = SessionLocal()

    try:

        PopulationPipeline.run(
            db=db,
            stats_ym=stats_ym,
            admm_codes=admin_codes,
        )

    finally:

        db.close()


if __name__ == "__main__":

    main()