from decimal import Decimal

from src.transactions.transaction_factory import TransactionFactory
from src.accounts.bank_account import BankAccount
from src.accounts.premium_account import PremiumAccount
from src.bank import Bank
from src.enums import Currency
from src.models.client import Client
from src.transactions.processor import TransactionProcessor
from src.transactions.queue import TransactionQueue


def main():
    bank = Bank("My Bank")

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
            owner=clients[0],
            currency=Currency.RUB,
            balance=Decimal("10000"),
        ),
        BankAccount(
            owner=clients[1],
            currency=Currency.USD,
            balance=Decimal("1000"),
        ),
        PremiumAccount(
            owner=clients[2],
            currency=Currency.RUB,
            balance=Decimal("20000"),
            overdraft_limit=Decimal("5000"),
            fee=Decimal("50"),
        ),
    ]

    for client, account in zip(clients, accounts):
        bank.add_client(client)
        bank.open_account(client.id, account)

    queue = TransactionQueue()

    processor = TransactionProcessor(
        bank=bank,
        queue=queue,
        exchange_rates={
            (Currency.RUB, Currency.USD): Decimal("0.01"),
            (Currency.USD, Currency.RUB): Decimal("100"),
        },
        external_fee=Decimal("1"),
        max_attempts=3,
    )

    factory = TransactionFactory(accounts)

    print("\n=== НАЧАЛЬНЫЙ БАЛАНС ===")

    for client, account in zip(clients, accounts):
        print(f"{client.full_name} | " f"{account.account_number} | " f"{account.balance} {account.currency}")

    print("\n=== ГЕНЕРАЦИЯ ТРАНЗАКЦИЙ ===")

    transactions = factory.create_batch(10)

    for index, transaction in enumerate(transactions, start=1):
        queue.add(transaction)
        print(f"{index}. {transaction}")

    print(f"\nРазмер очереди: {len(queue)}")

    print("\n=== ОБРАБОТКА ТРАНЗАКЦИЙ ===")

    for index, transaction in enumerate(
        processor.process_all(),
        start=1,
    ):
        print(f"{index}. {transaction}")

        if transaction.failure_reason:
            print(f"   Error: {transaction.failure_reason}")

    print("\n=== КОНЕЧНЫЙ БАЛАНС ===")

    for client, account in zip(clients, accounts):
        print(f"{client.full_name} | " f"{account.account_number} | " f"{account.balance} {account.currency}")

    print("\n=== ИСТОРИЯ ОШИБОК ===")

    for error in processor.errors:
        print(
            f"Транзакция: {error['transaction_id']} | " f"Попытка: {error['attempt']} | " f"Ошибка: {error['message']}"
        )

    print("\n=== СТАТИСТИКА ===")
    print(f"Всего: {len(queue.get_all())}")
    print(f"Завершенных: {len(queue.get_completed())}")
    print(f"Ошибочных: {len(queue.get_failed())}")
    print(f"В статусе ожидания: {len(queue.get_pending())}")

    total_commission = sum(
        (t.commission for t in queue.get_completed() if t.currency == Currency.RUB),
        Decimal("0"),
    )

    print(f"Суммарная комиссия по транзакциям (RUB): {total_commission}")

    total_commission_usd = sum(
        (t.commission for t in queue.get_completed() if t.currency == Currency.USD),
        Decimal("0"),
    )

    print(f"Суммарная комиссия по транзакциям (USD): {total_commission_usd}")


if __name__ == "__main__":
    main()
