from datetime import datetime, timedelta
from decimal import Decimal

import pytest

from src.enums import (
    Currency,
    RiskLevel,
    TransactionType,
)
from src.transactions.transaction import Transaction


class TestRiskAnalyzer:
    @pytest.mark.parametrize(
        "amount, hour, transaction_type, expected_risk",
        [
            ("1000", 12, TransactionType.WITHDRAW, RiskLevel.LOW),
            ("99999", 12, TransactionType.WITHDRAW, RiskLevel.LOW),
            ("100000", 12, TransactionType.WITHDRAW, RiskLevel.MEDIUM),
            ("1000", 12, TransactionType.TRANSFER, RiskLevel.MEDIUM),
            ("100000", 12, TransactionType.TRANSFER, RiskLevel.HIGH),
            ("1000", 0, TransactionType.WITHDRAW, RiskLevel.HIGH),
            ("1000", 4, TransactionType.WITHDRAW, RiskLevel.HIGH),
            ("1000", 5, TransactionType.WITHDRAW, RiskLevel.LOW),
        ],
    )
    def test_risk_assessment(
        self,
        risk_analyzer,
        amount,
        hour,
        transaction_type,
        expected_risk,
    ):
        transaction = Transaction(
            type=transaction_type,
            amount=Decimal(amount),
            currency=Currency.RUB,
            sender="account1",
            recipient=("account2" if transaction_type == TransactionType.TRANSFER else None),
        )

        result = risk_analyzer.analyze(
            transaction=transaction,
            client_id="client1",
            amount_rub=transaction.amount,
            now=datetime(2026, 12, 15, hour),
        )

        assert result.level == expected_risk

    def test_frequent_transactions(self, risk_analyzer):
        now = datetime(2026, 12, 15, 12)

        for index in range(5):
            transaction = Transaction(
                type=TransactionType.WITHDRAW,
                amount=Decimal("100"),
                currency=Currency.RUB,
                sender="account1",
            )

            result = risk_analyzer.analyze(
                transaction=transaction,
                client_id="client1",
                amount_rub=transaction.amount,
                now=now + timedelta(seconds=index),
            )

        assert result.level == RiskLevel.MEDIUM
        assert "Частые транзакции" in result.reasons

    def test_known_recipient(self, risk_analyzer):
        transaction = Transaction(
            type=TransactionType.TRANSFER,
            amount=Decimal("1000"),
            currency=Currency.RUB,
            sender="account1",
            recipient="account2",
        )

        now = datetime(2026, 12, 15, 12)

        result = risk_analyzer.analyze(
            transaction,
            "client1",
            transaction.amount,
            now,
        )

        assert result.level == RiskLevel.MEDIUM

        risk_analyzer.register_success(
            transaction,
            "client1",
        )

        result = risk_analyzer.analyze(
            transaction,
            "client1",
            transaction.amount,
            now + timedelta(seconds=1),
        )

        assert result.level == RiskLevel.LOW

    def test_frequency_window_expiration(self, risk_analyzer):
        now = datetime(2026, 12, 15, 12)

        for index in range(6):
            transaction = Transaction(
                type=TransactionType.WITHDRAW,
                amount=Decimal("100"),
                currency=Currency.RUB,
                sender="account1",
            )

            result = risk_analyzer.analyze(
                transaction,
                "client1",
                transaction.amount,
                now + timedelta(minutes=index * 2),
            )

            assert result.level == RiskLevel.LOW
