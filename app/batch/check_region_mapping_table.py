from sqlalchemy import text

from app.core.database import SessionLocal


def main() -> None:
    db = SessionLocal()

    try:
        rows = db.execute(
            text(
                """
                SHOW CREATE TABLE region
                """
            )
        )

        for row in rows:
            print(
                row[1]
            )

    finally:
        db.close()


if __name__ == "__main__":
    main()