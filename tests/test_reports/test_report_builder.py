import csv
import json
from decimal import Decimal

import pytest

from src.enums import (
    AuditLevel,
    Currency,
    TransactionType,
)
from src.transactions.transaction import Transaction


class TestReportBuilder:

    def test_build_client_report(
        self,
        report_builder,
        accounts,
    ):
        account = accounts[0]
        client = account.owner

        report = report_builder.build_client_report(client.id)

        assert report["client_id"] == client.id
        assert report["full_name"] == client.full_name
        assert report["accounts_count"] >= 1
        assert report["balances"]["RUB"] >= account.balance
        assert "risk_profile" in report
        assert "transactions" in report

    def test_unknown_client(self, report_builder):
        with pytest.raises(ValueError):
            report_builder.build_client_report("unknown_client")

    def test_build_bank_report(
        self,
        report_builder,
        accounts,
        bank,
    ):
        report = report_builder.build_bank_report()

        assert report["clients_count"] == len(bank.clients)
        assert report["accounts_count"] == len(bank.accounts)

        assert report["total_balances"]["RUB"] == (bank.get_total_balance(Currency.RUB))

        assert report["transactions_count"] == 0
        assert report["success_rate"] == 0

    def test_build_risk_report(
        self,
        report_builder,
        audit_log,
    ):
        for level in ["LOW", "MEDIUM", "HIGH"]:
            audit_log.log(
                level=AuditLevel.INFO,
                event="risk_assessment",
                message="Risk assessment",
                details={"risk_level": level},
            )

        audit_log.log(
            level=AuditLevel.CRITICAL,
            event="suspicious_transaction",
            message="Transaction blocked",
            details={
                "risk_level": "HIGH",
                "score": 3,
                "reasons": ["Large transaction amount"],
            },
        )

        report = report_builder.build_risk_report()

        assert report["assessments_count"] == 3
        assert report["suspicious_operations_count"] == 1

        assert report["risk_levels"] == {
            "LOW": 1,
            "MEDIUM": 1,
            "HIGH": 1,
        }

    def test_export_to_json(self, report_builder):
        report = {
            "clients_count": 5,
            "balance": Decimal("10000"),
        }

        path = report_builder.export_to_json(
            report,
            "test.json",
        )

        assert path.exists()

        data = json.loads(path.read_text(encoding="utf-8"))

        assert data["clients_count"] == 5
        assert data["balance"] == "10000"

    def test_export_to_csv(self, report_builder):
        records = [
            {"client": "Ivan", "balance": 1000},
            {"client": "Anna", "balance": 2000},
        ]

        path = report_builder.export_to_csv(
            records,
            "test.csv",
        )

        assert path.exists()

        with path.open(
            encoding="utf-8-sig",
            newline="",
        ) as file:
            rows = list(csv.DictReader(file, delimiter=";"))

        assert len(rows) == 2
        assert rows[0]["client"] == "Ivan"
        assert rows[1]["balance"] == "2000"

    def test_export_empty_csv(self, report_builder):
        path = report_builder.export_to_csv(
            [],
            "empty.csv",
        )

        assert path.exists()
        assert path.stat().st_size == 0

    def test_export_transactions(
        self,
        report_builder,
        accounts,
        queue,
    ):
        transaction = Transaction(
            type=TransactionType.WITHDRAW,
            amount=Decimal("100"),
            currency=Currency.RUB,
            sender=accounts[0].account_number,
        )

        queue.add(transaction)

        path = report_builder.export_transactions()

        with path.open(
            encoding="utf-8-sig",
            newline="",
        ) as file:
            rows = list(csv.DictReader(file, delimiter=";"))

        assert len(rows) == 1
        assert rows[0]["id"] == transaction.id
        assert rows[0]["amount"] == "100"

    def test_record_balance(
        self,
        report_builder,
        accounts,
    ):
        report_builder.record_balance()

        accounts[0].deposit(Decimal("1000"))

        report_builder.record_balance()

        history = report_builder.balance_history

        assert len(history) == 2

        assert history[1]["balance"] == (history[0]["balance"] + Decimal("1000"))

    def test_save_charts(
        self,
        report_builder,
        accounts,
        queue,
    ):
        queue.add(
            Transaction(
                type=TransactionType.WITHDRAW,
                amount=Decimal("100"),
                currency=Currency.RUB,
                sender=accounts[0].account_number,
            )
        )

        report_builder.record_balance()

        accounts[0].deposit(Decimal("1000"))

        report_builder.record_balance()

        paths = report_builder.save_charts()

        assert len(paths) == 4

        expected_names = {
            "transaction_statuses.png",
            "client_balances.png",
            "risk_levels.png",
            "balance_history.png",
        }

        assert {path.name for path in paths} == expected_names

        for path in paths:
            assert path.exists()
            assert path.stat().st_size > 0

            assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"

    def test_save_empty_charts(self, report_builder):
        paths = report_builder.save_charts()

        assert len(paths) == 4

        for path in paths:
            assert path.exists()
            assert path.stat().st_size > 0
