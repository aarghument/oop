from decimal import Decimal

from src.accounts.investment_account import (
    InvestmentAccount,
    InvestmentAsset,
)
from src.accounts.premium_account import PremiumAccount
from src.accounts.savings_account import SavingsAccount
from src.enums import Currency
from src.models import Client

growth_rates = {
    "stocks": Decimal("10"),
    "bonds": Decimal("4"),
    "etf": Decimal("7"),
}


def demonstrate_savings_account(owner: Client) -> None:
    print("\n=== НАКОПИТЕЛЬНЫЙ СЧЕТ ===")

    account = SavingsAccount(
        owner=owner,
        currency=Currency.RUB,
        balance=Decimal("100000"),
        min_balance=Decimal("10000"),
        interest_rate=Decimal("0.12"),
    )

    print(account.get_account_info())

    account.deposit(Decimal("20000"))
    print(f"Баланс после пополнения: {account.balance}")

    account.withdraw(Decimal("5000"))
    print(f"Баланс после снятия: {account.balance}")

    account._apply_monthly_interest()
    print(f"Баланс после начисления процентов: {account.balance}")

    print(account.get_account_info())


def demonstrate_premium_account(owner: Client) -> None:
    print("\n=== ПРЕМИУМ СЧЕТ ===")

    account = PremiumAccount(
        owner=owner,
        currency=Currency.RUB,
        balance=Decimal("50000"),
        overdraft_limit=Decimal("20000"),
        fee=Decimal("50"),
    )

    print(account.get_account_info())

    account.deposit(Decimal("10000"))
    print(f"Баланс после пополнения: {account.balance}")

    account.withdraw(Decimal("20000"))
    print(f"Баланс после снятия: {account.balance}")

    account.withdraw(Decimal("45000"))
    print(f"Баланс после использования овердрафта: {account.balance}")

    account.deposit(Decimal("10000"))
    print(f"Баланс после погашения задолженности: {account.balance}")

    print(account.get_account_info())


def demonstrate_investment_account(owner: Client) -> None:
    print("\n=== ИНВЕСТИЦИОННЫЙ СЧЕТ ===")

    account = InvestmentAccount(
        owner=owner,
        currency=Currency.RUB,
        balance=Decimal("150000"),
    )

    growth_rates = {
        "stocks": Decimal("10"),
        "bonds": Decimal("4"),
        "etf": Decimal("7"),
    }

    assets = [
        InvestmentAsset(
            name="Sberbank",
            type="stocks",
            quantity=Decimal("100"),
            current_price=Decimal("300"),
        ),
        InvestmentAsset(
            name="Government bonds",
            type="bonds",
            quantity=Decimal("20"),
            current_price=Decimal("1000"),
        ),
        InvestmentAsset(
            name="Index ETF",
            type="etf",
            quantity=Decimal("10"),
            current_price=Decimal("5000"),
        ),
    ]

    print(account.get_account_info(growth_rates=growth_rates))

    account.deposit(Decimal("10000"))
    account.transfer_to_investment(Decimal("100000"))
    for asset in assets:
        account.buy_asset(asset)

    print(f"Ожидаемый годовой прирост: " f"{account.project_yearly_growth(growth_rates):.2f}")

    print(f"Ожидаемая стоимость портфеля через год: " f"{account.project_portfolio_value_in_year(growth_rates):.2f}")

    account.update_asset_price("Sberbank", Decimal("350"))

    print(f"Стоимость портфеля после изменения цены: " f"{account.total_portfolio_value}")

    account.sell_asset("Sberbank", Decimal("20"))

    print(f"Инвестиционный баланс после продажи: " f"{account.investment_balance}")

    account.transfer_from_investment(Decimal("5000"))

    account.withdraw(Decimal("10000"))

    print(account.get_account_info(growth_rates=growth_rates))


def main() -> None:
    owner = Client(full_name="Иван Иванов", email="test@test.com", phone="+79991111111", age=26)

    demonstrate_savings_account(owner)
    demonstrate_premium_account(owner)
    demonstrate_investment_account(owner)


if __name__ == "__main__":
    main()
