class CommercialReport:

    @staticmethod
    def print_summary(
        restaurant_count: int,
        convenience_count: int,
        medical_count: int,
        education_count: int,
        saved_region_count: int,
        failed_region_count: int,
    ) -> None:

        print()

        print("===== Commercial Report =====")

        print(
            f"restaurant_count={restaurant_count}"
        )

        print(
            f"convenience_facility_count="
            f"{convenience_count}"
        )

        print(
            f"medical_facility_count="
            f"{medical_count}"
        )

        print(
            f"education_leisure_facility_count="
            f"{education_count}"
        )

        print(
            f"saved_region_count="
            f"{saved_region_count}"
        )

        print(
            f"failed_region_count="
            f"{failed_region_count}"
        )

        print("=============================")