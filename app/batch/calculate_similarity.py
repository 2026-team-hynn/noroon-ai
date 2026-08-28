from app.core.config import settings
from app.core.database import SessionLocal
from app.services.similarity_service import (
    SimilarityService,
)


def main() -> None:
    db = SessionLocal()

    try:
        service = SimilarityService()

        saved_count = service.build(
            db=db,
            feature_version=settings.FEATURE_VERSION,
            housing_data_version=settings.DATA_VERSION,
            population_data_version=(
                settings.POPULATION_DATA_VERSION
            ),
            model_version=settings.MODEL_VERSION,
            top_n=settings.SIMILARITY_TOP_N,
        )

        print("===== region similarity =====")
        print(
            "saved_similarity_count="
            f"{saved_count}"
        )
        print("=============================")

    finally:
        db.close()


if __name__ == "__main__":
    main()