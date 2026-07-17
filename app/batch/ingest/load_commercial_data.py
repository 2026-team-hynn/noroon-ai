from app.core.database import SessionLocal
from app.pipelines.commercial_pipeline import (
    CommercialPipeline,
)


def main() -> None:

    db = SessionLocal()

    try:

        CommercialPipeline.run(
            db=db,
        )

    finally:

        db.close()


if __name__ == "__main__":
    main()