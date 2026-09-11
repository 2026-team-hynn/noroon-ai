from app.core.database import (
    SessionLocal,
)

from app.pipelines.living_pipeline import (
    LivingPipeline,
)


def main() -> None:

    db = SessionLocal()

    try:

        LivingPipeline.run(
            db=db,
            crtr_dd="20260803",
        )

    finally:

        db.close()


if __name__ == "__main__":

    main()