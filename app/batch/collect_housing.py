from app.core.database import (
    SessionLocal,
)
from app.pipelines.housing_pipeline import (
    HousingPipeline,
)


def main() -> None:
    db = SessionLocal()

    try:
        HousingPipeline.run(
            db=db,
        )

    finally:
        db.close()


if __name__ == "__main__":
    main()