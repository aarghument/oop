from decimal import Decimal

from src.models.account_owner import AccountOwner
from src.accounts.bank_account import BankAccount
from src.enums import AccountStatus, Currency


def main():
    owner = AccountOwner(
        full_name="Иван Иванов",
        phone="+79991112233",
        email="<EMAIL>",
    )

    # 1. Создание активного счёта
    active_account = BankAccount(
        owner=owner,
        currency=Currency.RUB,
        balance=Decimal("10000"),
    )

    # 2. Создание замороженного счёта
    frozen_account = BankAccount(
        owner=owner,
        currency=Currency.RUB,
        balance=Decimal("5000"),
        status=AccountStatus.FROZEN
    )


    print("=== СОЗДАННЫЕ СЧЕТА ===")

    for account in (active_account, frozen_account):
        print(
            f"{account.account_number} | "
            f"{account.status.value} | "
            f"{account.balance} {account.currency.value}"
        )


    print("\n=== ЗАМОРОЖЕННЫЙ СЧЁТ ===")


    for operation, amount in [
        (frozen_account.deposit, Decimal("1000")),
        (frozen_account.withdraw, Decimal("500")),
    ]:
        try:
            operation(amount)
        except Exception as error:
            print(f"[BLOCKED] {operation.__name__}: {error}")
        else:
            raise AssertionError(
                f"Операция {operation.__name__} "
                "не должна выполняться на замороженном счёте"
            )


    print("\n=== ПОПОЛНЕНИЕ ===")

    active_account.deposit(Decimal("3000"))


    print("[SUCCESS] Пополнение: +3000 RUB")
    print(f"Баланс: {active_account.balance} RUB")

    print("\n=== СНЯТИЕ ===")

    active_account.withdraw(Decimal("2000"))


    print("[SUCCESS] Снятие: -2000 RUB")
    print(f"Баланс: {active_account.balance} RUB")

    print("\n=== РЕЗУЛЬТАТЫ ===")


    print(f"Активный счёт: {active_account.balance} RUB")
    print(f"Замороженный счёт: {frozen_account.balance} RUB")


if __name__ == "__main__":
    main()