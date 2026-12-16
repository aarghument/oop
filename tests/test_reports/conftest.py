from decimal import Decimal

import pytest

from src.accounts.bank_account import BankAccount
from src.audit.audit_log import AuditLog
from src.bank import Bank
from src.enums import Currency
from src.models import Client
from src.reports.builder import ReportBuilder
from src.transactions.queue import TransactionQueue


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


@pytest.fixture
def queue():
    return TransactionQueue()


@pytest.fixture
def audit_log(tmp_path):
    return AuditLog(file_path=str(tmp_path / "audit.jsonl"))


@pytest.fixture
def report_builder(bank, queue, audit_log, tmp_path):
    return ReportBuilder(
        bank=bank,
        queue=queue,
        audit_log=audit_log,
        output_dir=str(tmp_path / "test_reports"),
    )
