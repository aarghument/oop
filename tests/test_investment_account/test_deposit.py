from decimal import Decimal

import pytest


class TestInvestmentAccountDeposit:
    @pytest.mark.parametrize(
        "amount, expected_balance",
        [
            ("100", "100100"),
            ("500", "100500"),
            ("1000", "101000"),
            ("0.01", "100000.01"),
        ],
    )
    def test_deposit(
        self,
        investment_account,
        amount,
        expected_balance,
    ):
        investment_account.deposit(Decimal(amount))

        assert investment_account._balance == Decimal(expected_balance)
        assert investment_account.investment_balance == Decimal("0")
        assert investment_account.portfolio == []

    @pytest.mark.parametrize("amount", ["0", "-100", "-0.01"])
    def test_deposit_invalid_amount(self, investment_account, amount):
        initial_balance = investment_account._balance

        with pytest.raises(ValueError):
            investment_account.deposit(Decimal(amount))

        assert investment_account._balance == initial_balance

    def test_deposit_does_not_change_investment_balance(
        self,
        investment_account,
    ):
        investment_account.transfer_to_investment(Decimal("10000"))
        investment_account.deposit(Decimal("5000"))

        assert investment_account._balance == Decimal("95000")
        assert investment_account.investment_balance == Decimal("10000")
