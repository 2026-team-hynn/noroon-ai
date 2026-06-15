from app.core.database import SessionLocal
from app.models.region import Region


def main() -> None:
    db = SessionLocal()

    try:
        row = (
            db.query(Region)
            .filter(
                Region.region_code
                == "1111010100"
            )
            .first()
        )

        print(
            f"code=[{row.region_code}]"
        )

        print(
            f"length={len(row.region_code)}"
        )

        print(
            type(
                row.region_code
            )
        )

    finally:
        db.close()


if __name__ == "__main__":
    main()