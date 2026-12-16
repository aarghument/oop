from decimal import Decimal

import pytest

from src.accounts.investment_account import AssetType, InvestmentAsset
from src.exceptions import InsufficientFundsError


class TestInvestmentAccountWithdraw:

    @pytest.mark.parametrize(
        "amount, expected_balance",
        [
            ("100", "99900"),
            ("500", "99500"),
            ("1000", "99000"),
            ("0.01", "99999.99"),
            ("100000", "0"),
        ],
    )
    def test_withdraw(
        self,
        investment_account,
        amount,
        expected_balance,
    ):
        investment_account.withdraw(Decimal(amount))

        assert investment_account._balance == Decimal(expected_balance)
        assert investment_account.investment_balance == Decimal("0")
        assert investment_account.portfolio == []

    @pytest.mark.parametrize("amount", ["0", "-100", "-0.01"])
    def test_withdraw_invalid_amount(self, investment_account, amount):
        initial_balance = investment_account._balance

        with pytest.raises(ValueError):
            investment_account.withdraw(Decimal(amount))

        assert investment_account._balance == initial_balance

    @pytest.mark.parametrize("amount", ["100000.01", "200000"])
    def test_withdraw_insufficient_funds(
        self,
        investment_account,
        amount,
    ):
        initial_balance = investment_account._balance

        with pytest.raises(InsufficientFundsError):
            investment_account.withdraw(Decimal(amount))

        assert investment_account._balance == initial_balance

    def test_withdraw_does_not_change_investment_balance(
        self,
        investment_account,
    ):
        investment_account.transfer_to_investment(Decimal("10000"))
        investment_account.withdraw(Decimal("5000"))

        assert investment_account._balance == Decimal("85000")
        assert investment_account.investment_balance == Decimal("10000")

    def test_withdraw_cannot_use_investment_balance(
        self,
        investment_account,
    ):
        investment_account.transfer_to_investment(Decimal("90000"))

        with pytest.raises(InsufficientFundsError):
            investment_account.withdraw(Decimal("20000"))

        assert investment_account._balance == Decimal("10000")
        assert investment_account.investment_balance == Decimal("90000")

    def test_withdraw_cannot_use_portfolio_value(
        self,
        investment_account,
    ):
        investment_account.transfer_to_investment(Decimal("100000"))

        investment_account.buy_asset(
            InvestmentAsset(
                name="Stocks",
                type=AssetType("stocks"),
                quantity=Decimal("100"),
                current_price=Decimal("1000"),
            )
        )

        with pytest.raises(InsufficientFundsError):
            investment_account.withdraw(Decimal("1000"))

        assert investment_account._balance == Decimal("0")
        assert investment_account.total_portfolio_value == Decimal("100000")
        assert investment_account.investment_balance == Decimal("0")
