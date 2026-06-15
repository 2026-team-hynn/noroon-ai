from sqlalchemy import text

from app.core.database import SessionLocal


def main() -> None:
    db = SessionLocal()

    try:
        region_count = (
            db.query(Region)
            .count()
        )

        if region_count == 0:
            print(
                "loading regions..."
            )

            regions = load_regions()

            print(
                f"regions={len(regions)}"
            )

            db.bulk_save_objects(
                regions
            )

            db.commit()

            print(
                "region insert complete"
            )
        else:
            print(
                f"region already exists ({region_count})"
            )

        mapping_count = (
            db.query(
                RegionMapping
            ).count()
        )
        if mapping_count == 0:
            mappings = (
                load_region_mappings()
            )

            print(
                f"mappings={len(mappings)}"
            )

            db.bulk_save_objects(
                mappings
            )

            db.commit()

            print(
                "mapping insert complete"
            )
        else:
            print(
                f"mapping already exists ({mapping_count})"
            )

    finally:
        db.close()

if __name__ == "__main__":
    main()