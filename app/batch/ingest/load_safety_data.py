from app.core.database import (
    SessionLocal,
)
from app.pipelines.safety_pipeline import (
    SafetyPipeline,
)


def main():

    db = SessionLocal()

    try:

        SafetyPipeline.run(
            db=db,
        )

    finally:

        db.close()


if __name__ == "__main__":
    main()