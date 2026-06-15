from app.core.database import SessionLocal
from app.models.region import Region


def main() -> None:
    db = SessionLocal()

    try:
        rows = (
            db.query(Region)
            .limit(5)
            .all()
        )

        for row in rows:
            print(
                row.region_code,
                row.region_name,
            )

    finally:
        db.close()


if __name__ == "__main__":
    main()