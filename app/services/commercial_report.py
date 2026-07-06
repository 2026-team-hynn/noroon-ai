from app.utils.logger import get_logger
logger = get_logger(__name__)

class CommercialReport:

    @staticmethod
    def print_summary(
        restaurant_count: int,
        convenience_count: int,
        medical_count: int,
        education_count: int,
        saved_region_count: int,
    ) -> None:

        logger.info()

        logger.info("===== Commercial Report =====")

        logger.info(
            f"restaurant_count={restaurant_count}"
        )

        logger.info(
            f"convenience_facility_count="
            f"{convenience_count}"
        )

        logger.info(
            f"medical_facility_count="
            f"{medical_count}"
        )

        logger.info(
            f"education_leisure_facility_count="
            f"{education_count}"
        )

        logger.info(
            f"saved_region_count="
            f"{saved_region_count}"
        )

        logger.info("=============================")