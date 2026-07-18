from app.core.database import (
    SessionLocal,
)
from app.pipelines.living_pipeline import (
    LivingPipeline,
)


def main():

    db = SessionLocal()

    try:

        LivingPipeline.run(
            db=db,
        )

    finally:

        db.close()


if __name__ == "__main__":

    main()