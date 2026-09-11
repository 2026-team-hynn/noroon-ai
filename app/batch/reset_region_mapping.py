from sqlalchemy import text

from app.core.database import SessionLocal


def main() -> None:
    db = SessionLocal()

    try:
        db.execute(
            text(
                """
                DELETE FROM region_mapping
                """
            )
        )

        db.commit()

        print(
            "region_mapping cleared"
        )

    finally:
        db.close()


if __name__ == "__main__":
    main()