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
        print()

        print("===== housing report =====")

        print(
            f"officetel_mode={officetel_mode}"
        )

        print(
            f"rowhouse_mode={rowhouse_mode}"
        )

        print(
            f"apartment_mode={apartment_mode}"
        )

        print(
            f"average_cost={average_cost}"
        )

        print(
            f"mapped_count={mapped_count}"
        )

        print(
            f"failed_count={failed_count}"
        )

        print("==========================")