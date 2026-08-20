from app.core.database import (
    SessionLocal,
)
from app.pipelines.noise_pipeline import (
    NoisePipeline,
)


def main():

    db = SessionLocal()

    try:

        NoisePipeline.run(
            db=db,
        )

    finally:

        db.close()


if __name__ == "__main__":

    main()