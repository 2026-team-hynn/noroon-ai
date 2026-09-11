from app.core.database import (
    SessionLocal,
)
from app.pipelines.area_pipeline import (
    AreaPipeline,
)


def main() -> None:

    db = SessionLocal()

    try:

        AreaPipeline.run(
            db=db,
        )

    finally:

        db.close()


if __name__ == "__main__":

    main()