from app.core.database import SessionLocal
from app.similarity.similarity_service import (
    SimilarityService,
)


DATA_VERSION = "v1"


def main() -> None:
    db = SessionLocal()

    try:
        service = SimilarityService()

        service.calculate(
            db=db,
            data_version=DATA_VERSION,
        )

    finally:
        db.close()


if __name__ == "__main__":
    main()