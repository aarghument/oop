from datetime import datetime

from src.enums import TransactionStatus
from src.exceptions import InvalidOperationError
from src.transactions.transaction import Transaction


class TransactionQueue:
    def __init__(self):
        self._transactions: dict[str, Transaction] = {}

    def add(self, transaction: Transaction) -> None:
        if not isinstance(transaction, Transaction):
            raise TypeError("Неверный тип транзакции")

        if transaction.id in self._transactions:
            raise ValueError("Транзакция с таким id уже есть")

        if transaction.status != TransactionStatus.PENDING:
            raise InvalidOperationError("Транзакция не находится в статусе ожидания")

        self._transactions[transaction.id] = transaction

    def get(self, transaction_id: str) -> Transaction:
        if transaction_id not in self._transactions:
            raise ValueError("Транзакция с таким id не найдена")

        return self._transactions[transaction_id]

    def get_next(self) -> Transaction | None:
        ready_transactions = [transaction for transaction in self._transactions.values() if transaction.is_ready]

        if not ready_transactions:
            return None

        transaction = min(
            ready_transactions,
            key=lambda item: (
                item.priority,
                item.created_at,
            ),
        )

        transaction.set_status(TransactionStatus.PROCESSING)

        return transaction

    def cancel(self, transaction_id: str) -> None:
        transaction = self.get(transaction_id)

        if transaction.status != TransactionStatus.PENDING:
            raise InvalidOperationError("Отменить можно только транзакции в статусе ожидания")

        transaction.set_status(TransactionStatus.CANCELLED)

    def postpone(
        self,
        transaction_id: str,
        scheduled_at: datetime,
    ) -> None:
        transaction = self.get(transaction_id)

        if transaction.status != TransactionStatus.PENDING:
            raise InvalidOperationError("Отложить можно только транзакции в статусе ожидания")

        if scheduled_at <= datetime.now():
            raise ValueError("Неверное время планирования")

        transaction.scheduled_at = scheduled_at
        transaction.updated_at = datetime.now()

    def get_pending(self) -> list[Transaction]:
        return [
            transaction
            for transaction in self._transactions.values()
            if transaction.status == TransactionStatus.PENDING
        ]

    def get_completed(self) -> list[Transaction]:
        return [
            transaction
            for transaction in self._transactions.values()
            if transaction.status == TransactionStatus.COMPLETED
        ]

    def get_failed(self) -> list[Transaction]:
        return [
            transaction for transaction in self._transactions.values() if transaction.status == TransactionStatus.FAILED
        ]

    def get_all(self) -> list[Transaction]:
        return list(self._transactions.values())

    def __len__(self) -> int:
        return len(self.get_pending())
