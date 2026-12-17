from decimal import Decimal

import pytest

from src.accounts.bank_account import BankAccount
from src.audit.audit_log import AuditLog
from src.audit.risk_analyzer import RiskAnalyzer
from src.bank import Bank
from src.enums import Currency
from src.models import Client
from src.transactions.processor import TransactionProcessor
from src.transactions.queue import TransactionQueue


@pytest.fixture
def audit_log(tmp_path):
    return AuditLog(str(tmp_path / "audit.jsonl"))


@pytest.fixture
def risk_analyzer():
    return RiskAnalyzer()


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
def bank():
    return Bank("Test Bank")


@pytest.fixture
def queue():
    return TransactionQueue()


@pytest.fixture
def processor(bank, queue, audit_log):
    return TransactionProcessor(
        bank=bank,
        queue=queue,
        audit_log=audit_log,
        risk_analyzer=RiskAnalyzer(),
        external_fee=Decimal("1"),
        max_attempts=3,
    )


@pytest.fixture
def accounts(bank, client, second_client):
    accounts = []

    for owner in (client, second_client):
        bank.add_client(owner)

        account = BankAccount(
            owner=owner,
            currency=Currency.RUB,
            balance=Decimal("10000"),
        )

        bank.open_account(owner.id, account)
        accounts.append(account)

    return accounts
