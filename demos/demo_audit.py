from decimal import Decimal
from pprint import pprint

from src.transactions.transaction_factory import TransactionFactory
from src.accounts.bank_account import BankAccount
from src.audit.audit_log import AuditLog
from src.audit.risk_analyzer import RiskAnalyzer
from src.bank import Bank
from src.enums import Currency, TransactionType
from src.models.client import Client
from src.transactions.processor import TransactionProcessor
from src.transactions.queue import TransactionQueue
from src.transactions.transaction import Transaction


def main():
    bank = Bank("Demo Bank")

    clients = [
        Client(
            full_name="Иван Иванов",
            age=25,
            phone="+79990000001",
        ),
        Client(
            full_name="Петр Петров",
            age=35,
            phone="+79990000002",
        ),
        Client(
            full_name="Анна Смирнова",
            age=28,
            phone="+79990000003",
        ),
    ]

    accounts = [
        BankAccount(
            owner=client,
            currency=Currency.RUB,
            balance=Decimal("500000"),
        )
        for client in clients
    ]

    for client, account in zip(clients, accounts):
        bank.add_client(client)
        bank.open_account(client.id, account)

    audit_log = AuditLog("logs/demo_audit.jsonl")

    risk_analyzer = RiskAnalyzer(
        large_amount=Decimal("100000"),
        frequency_limit=5,
        frequency_window=60,
    )

    queue = TransactionQueue()

    processor = TransactionProcessor(
        bank=bank,
        queue=queue,
        audit_log=audit_log,
        risk_analyzer=risk_analyzer,
    )

    factory = TransactionFactory(accounts)

    print("\n=== НАЧАЛЬНЫЕ БАЛАНСЫ ===")

    for account in accounts:
        print(f"{account.owner.full_name}: " f"{account.balance} {account.currency}")

    # Генерация случайных транзакций

    transactions = factory.create_batch(10)

    # Крупное снятие средств

    transactions.append(
        Transaction(
            type=TransactionType.WITHDRAW,
            amount=Decimal("150000"),
            currency=Currency.RUB,
            sender=accounts[0].account_number,
        )
    )

    # Крупные переводы новым получателям

    for index in range(3):
        transactions.append(
            Transaction(
                type=TransactionType.EXTERNAL_TRANSFER,
                amount=Decimal("150000"),
                currency=Currency.RUB,
                sender=accounts[0].account_number,
                recipient=f"NEW_ACCOUNT_{index}",
            )
        )

    # Частые операции одного клиента

    for _ in range(6):
        transactions.append(
            Transaction(
                type=TransactionType.WITHDRAW,
                amount=Decimal("100"),
                currency=Currency.RUB,
                sender=accounts[1].account_number,
            )
        )

    print("\n=== ГЕНЕРАЦИЯ ТРАНЗАКЦИЙ ===")

    for index, transaction in enumerate(transactions, start=1):
        queue.add(transaction)
        print(f"{index}. {transaction}")

    print("\n=== ОБРАБОТКА ТРАНЗАКЦИЙ ===")

    for transaction in processor.process_all():
        print(
            f"{transaction.id[:8]} | "
            f"{transaction.type.value} | "
            f"{transaction.amount} {transaction.currency} | "
            f"{transaction.status.value}"
        )

        if transaction.failure_reason:
            print(f"Причина отказа: {transaction.failure_reason}")

    print("\n=== ПОДОЗРИТЕЛЬНЫЕ ОПЕРАЦИИ ===")

    for entry in audit_log.get_suspicious_operations():
        print(
            f"\nТранзакция: {entry.transaction_id}\n"
            f"Клиент: {entry.client_id}\n"
            f"Уровень риска: {entry.details['risk_level']}\n"
            f"Баллы риска: {entry.details['score']}\n"
            f"Причины: {', '.join(entry.details['reasons'])}"
        )

    print("\n=== РИСК-ПРОФИЛИ КЛИЕНТОВ ===")

    for client in clients:
        print(f"\nКлиент: {client.full_name}")
        print(f"Подозрительный: {client.is_suspicious}")

        pprint(audit_log.get_client_risk_profile(client.id))

    print("\n=== СТАТИСТИКА ОШИБОК ===")

    pprint(audit_log.get_error_statistics())

    print("\n=== ИТОГОВЫЕ БАЛАНСЫ ===")

    for account in accounts:
        print(f"{account.owner.full_name}: " f"{account.balance} {account.currency}")

    print("\n=== СТАТИСТИКА ТРАНЗАКЦИЙ ===")

    print(f"Всего: {len(queue.get_all())}")
    print(f"Выполнено: {len(queue.get_completed())}")
    print(f"Отклонено: {len(queue.get_failed())}")
    print(f"Ожидают: {len(queue.get_pending())}")

    print("\n=== АУДИТ ===")

    print(f"Количество записей: {len(audit_log.entries)}")
    print(f"Файл журнала: {audit_log.file_path}")


if __name__ == "__main__":
    main()
