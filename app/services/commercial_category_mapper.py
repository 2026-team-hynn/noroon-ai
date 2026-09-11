from app.core.constants.dataset import (
    DatasetCode,
)

from app.core.constants.metric import (
    MetricKey,
)

class CommercialCategoryMapper:

    @classmethod
    def get_metric_key(
        cls,
        inds_lcls_cd: str,
        inds_mcls_cd: str,
        inds_scls_cd: str,
    ) -> str | None:

        if inds_lcls_cd.startswith("I2"):
            return MetricKey.RESTAURANT_COUNT

        if (
            inds_mcls_cd.startswith("G204")
            or inds_mcls_cd.startswith("G205")
            or inds_mcls_cd.startswith("G206")
            or inds_lcls_cd.startswith("S2")
        ):
            return "convenience_facility_count"

        if (
            inds_mcls_cd.startswith("G215")
            or inds_lcls_cd.startswith("Q1")
        ):
            return "medical_facility_count"

        if (
            inds_lcls_cd.startswith("P1")
            or inds_mcls_cd.startswith("R102")
        ):
            return "education_leisure_facility_count"

        return None