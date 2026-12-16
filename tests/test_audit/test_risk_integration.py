from decimal import Decimal

from src.enums import (
    Currency,
    TransactionType,
    TransactionStatus,
)
from src.transactions.transaction import Transaction


class TestRiskIntegration:
    def test_block_high_risk_transaction(
        self,
        accounts,
        queue,
        processor,
        audit_log,
        risk_analyzer,
        monkeypatch,
    ):
        account1, account2 = accounts

        processor.audit_log = audit_log
        processor.risk_analyzer = risk_analyzer
        processor.simulation_mode = True

        account1.deposit(Decimal("200000"))

        sender_balance = account1.balance
        recipient_balance = account2.balance

        transaction = Transaction(
            type=TransactionType.TRANSFER,
            amount=Decimal("100000"),
            currency=Currency.RUB,
            sender=account1.account_number,
            recipient=account2.account_number,
        )

        queue.add(transaction)
        processor.process_all()

        assert transaction.status == TransactionStatus.FAILED

        assert account1.balance == sender_balance
        assert account2.balance == recipient_balance

        assert "Крупная сумма транзакции" in transaction.failure_reason
        assert "Новый получатель" in transaction.failure_reason

        suspicious = audit_log.get_suspicious_operations()

        assert len(suspicious) == 1
        assert suspicious[0].details["risk_level"] == "HIGH"

        profile = audit_log.get_client_risk_profile(
            account1.owner.id
        )

        assert profile["high_risk"] == 1
        assert profile["risk_level"] == "HIGH"