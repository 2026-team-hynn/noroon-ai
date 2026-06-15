from app.core.database import SessionLocal
from app.models.region_mapping import RegionMapping


def main() -> None:
    db = SessionLocal()

    try:
        print(
            db.query(
                RegionMapping
            ).count()
        )

    finally:
        db.close()


if __name__ == "__main__":
    main()