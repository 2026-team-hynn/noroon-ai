from app.utils.logger import get_logger

logger = get_logger(__name__)

class HousingReport:

    @staticmethod
    def print_summary(
        officetel_mode: float,
        rowhouse_mode: float,
        apartment_mode: float,
        average_cost: float,
        mapped_count: int,
        failed_count: int,
    ) -> None:

        logger.info(
            "===== Housing Report ====="
        )

        logger.info(
            "officetel_mode=%s",
            officetel_mode,
        )

        logger.info(
            "rowhouse_mode=%s",
            rowhouse_mode,
        )

        logger.info(
            "apartment_mode=%s",
            apartment_mode,
        )

        logger.info(
            "average_cost=%s",
            average_cost,
        )

        logger.info(
            "mapped_count=%s",
            mapped_count,
        )

        logger.info(
            "failed_count=%s",
            failed_count,
        )

        logger.info(
            "=========================="
        )