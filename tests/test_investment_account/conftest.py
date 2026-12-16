from decimal import Decimal

import pytest

from src.accounts.investment_account import InvestmentAccount
from src.enums import AccountStatus, Currency
from src.models import AccountOwner


@pytest.fixture
def owner():
    return AccountOwner(full_name="Иван Иванов", email="ivan.ivanov@mail.me", phone="+79888888888")


@pytest.fixture
def investment_account(owner):
    return InvestmentAccount(
        owner=owner,
        currency=Currency.RUB,
        balance=Decimal("100000"),
    )


@pytest.fixture
def frozen_premium_account(owner):
    return InvestmentAccount(
        owner=owner,
        currency=Currency.RUB,
        balance=Decimal("100000"),
        status=AccountStatus.FROZEN,
    )


@pytest.fixture
def closed_premium_account(owner):
    return InvestmentAccount(
        owner=owner,
        currency=Currency.RUB,
        balance=Decimal("100000"),
        status=AccountStatus.CLOSED,
    )


@pytest.fixture
def growth_rates():
    return {
        "stocks": Decimal("10"),
        "bonds": Decimal("4"),
        "etf": Decimal("7"),
    }
