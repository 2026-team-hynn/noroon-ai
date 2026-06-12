class HousingCostCalculator:
    @staticmethod
    def calculate(
        deposit: int,
        monthly_rent: int,
        contract_term: int,
    ) -> float:
        if contract_term <= 0:
            raise ValueError(
                "contract_term must be positive"
            )

        if monthly_rent == 0:
            return deposit / contract_term

        return (
            deposit
            + (monthly_rent * contract_term)
        ) / contract_term

    @staticmethod
    def parse_contract_term(
        contract_term: str,
    ) -> int:
        if not contract_term:
            return 24

        numbers = [
            s
            for s in contract_term.split("~")
            if s.strip()
        ]

        if len(numbers) != 2:
            return 24

        start = int(numbers[0])
        end = int(numbers[1])

        return max(
            end - start,
            1,
        )