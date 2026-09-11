from sqlalchemy import text

from app.core.database import SessionLocal


def main() -> None:
    db = SessionLocal()

    try:
        rows = db.execute(
            text(
                "SHOW DATABASES"
            )
        )

        for row in rows:
            print(row[0])

    finally:
        db.close()


if __name__ == "__main__":
    main()