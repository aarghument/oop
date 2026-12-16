from contextlib import nullcontext
from decimal import Decimal

import pytest

from src.accounts.investment_account import InvestmentAccount
from src.enums import Currency


class TestInvestmentAccountCreation:

    @pytest.mark.parametrize(
        "balance, expectation",
        [
            ("1000", nullcontext()),
            ("0.01", nullcontext()),
            ("0", nullcontext()),
            ("-1000", pytest.raises(ValueError)),
        ],
    )
    def test_creation(self, owner, balance, expectation):
        with expectation:
            account = InvestmentAccount(
                owner=owner,
                currency=Currency.RUB,
                balance=Decimal(balance),
            )

            assert account._balance == Decimal(balance)
            assert account.investment_balance == Decimal("0")
            assert account.total_portfolio_value == Decimal("0")
            assert account.portfolio == []
            assert account._currency == Currency.RUB
            assert account._owner == owner
