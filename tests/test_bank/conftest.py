from decimal import Decimal

import pytest

from src.accounts.bank_account import BankAccount
from src.bank import Bank
from src.enums import Currency
from src.models.client import Client


@pytest.fixture(autouse=True)
def allow_operations(monkeypatch):
    monkeypatch.setattr(
        Bank,
        "_validate_operation_time",
        staticmethod(lambda: None),
    )


@pytest.fixture
def bank():
    return Bank("Test Bank")


@pytest.fixture
def client():
    return Client(
        full_name="Иван Иванов",
        age=25,
        phone="+79990000001",
        email="ivan@example.com",
    )


@pytest.fixture
def second_client():
    return Client(
        full_name="Петр Петров",
        age=30,
        phone="+79990000002",
    )


@pytest.fixture
def registered_client(bank, client):
    bank.add_client(client)
    return client


@pytest.fixture
def account(client):
    return BankAccount(
        owner=client,
        currency=Currency.RUB,
        balance=Decimal("10000"),
    )


@pytest.fixture
def opened_account(bank, registered_client, account):
    bank.open_account(registered_client.id, account)
    return account
