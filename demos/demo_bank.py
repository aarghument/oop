from decimal import Decimal

from src.accounts.bank_account import BankAccount
from src.accounts.premium_account import PremiumAccount
from src.bank import Bank
from src.enums import Currency
from src.models.client import Client


def main():
    bank = Bank("My Bank")

    client1 = Client(
        full_name="Иван Иванов",
        age=25,
        phone="+79990000001",
        email="ivan@example.com",
    )

    client2 = Client(
        full_name="Петр Петров",
        age=35,
        phone="+79990000002",
        email="petr@example.com",
    )

    bank.add_client(client1)
    bank.add_client(client2)

    print("\n=== Регистрация клиентов ===")
    print(client1)
    print(client2)

    account1 = BankAccount(
        owner=client1,
        currency=Currency.RUB,
        balance=Decimal("10000"),
    )

    account2 = PremiumAccount(
        owner=client2,
        currency=Currency.RUB,
        balance=Decimal("50000"),
        overdraft_limit=Decimal("20000"),
        fee=Decimal("50"),
    )

    bank.open_account(client1.id, account1)
    bank.open_account(client2.id, account2)

    print("\n=== Открытие счетов ===")
    print(client1.accounts)
    print(client2.accounts)

    print("\n=== Аутентификация ===")
    print(bank.authenticate_client(client1.id, client1.phone))

    print("\n=== Пополнение счета ===")
    bank.deposit(
        client1.id,
        account1._account_number,
        Decimal("5000"),
    )
    print(account1.get_account_info())

    print("\n=== Снятие средств ===")
    bank.withdraw(
        client1.id,
        account1._account_number,
        Decimal("2000"),
    )
    print(account1.get_account_info())

    print("\n=== Заморозка счета ===")
    bank.freeze_account(account1._account_number)
    print(account1.status)

    print("\n=== Разморозка счета ===")
    bank.unfreeze_account(account1._account_number)
    print(account1.status)

    print("\n=== Неудачные попытки входа ===")
    for attempt in range(3):
        result = bank.authenticate_client(client2.id, "invalid")

        print(f"Попытка: {attempt + 1}, " f"результат: {result}, " f"статус: {client2.status}")

    print("\n=== Подозрительная активность ===")
    print(f"Клиент: {client2.full_name}")
    print(f"Подозрительный: {client2.is_suspicious}")
    print(f"Статус: {client2.status}")

    print("\n=== Попытка входа заблокированного клиента ===")
    print(bank.authenticate_client(client2.id, client2.phone))

    print("\n=== Поиск счетов клиента ===")
    for account in bank.search_accounts(client_id=client1.id):
        print(account.get_account_info())

    print("\n=== Общий баланс банка ===")
    print(bank.get_total_balance(Currency.RUB))

    print("\n=== Рейтинг клиентов ===")
    for position, (client, balance) in enumerate(
        bank.get_clients_ranking(Currency.RUB),
        start=1,
    ):
        print(f"{position}. {client.full_name}: {balance}")

    print("\n=== Закрытие счета ===")
    bank.withdraw(
        client1.id,
        account1._account_number,
        account1.balance,
    )

    bank.close_account(account1._account_number)
    print(account1.status)


if __name__ == "__main__":
    main()
