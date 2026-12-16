from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

from src.accounts.bank_account import BankAccount
from src.enums import AccountStatus, Currency
from src.exceptions import InsufficientFundsError, InvalidOperationError
from src.models import Client


class AssetType(StrEnum):
    STOCKS = "stocks"
    BONDS = "bonds"
    ETF = "etf"


@dataclass
class InvestmentAsset:
    name: str
    type: AssetType
    quantity: Decimal
    current_price: Decimal

    def __post_init__(self):
        self.type = AssetType(self.type)

        if self.quantity <= 0:
            raise ValueError("Количество активов должно быть положительным")

        if self.current_price <= 0:
            raise ValueError("Стоимость актива должна быть положительной")

    def get_value(self) -> Decimal:
        return self.quantity * self.current_price

    def __str__(self) -> str:
        return f"{self.name} ({self.type}): " f"{self.quantity} шт. по {self.current_price} " f"= {self.get_value()}"


class InvestmentAccount(BankAccount):
    def __init__(
        self,
        owner: Client,
        currency: Currency,
        balance: Decimal = Decimal("0"),
        account_number: str | None = None,
        status: AccountStatus = AccountStatus.ACTIVE,
    ):
        super().__init__(owner=owner, currency=currency, balance=balance, account_number=account_number, status=status)

        self._portfolio: list[InvestmentAsset] = []
        self._investment_balance = Decimal("0")

    @property
    def portfolio(self) -> list[InvestmentAsset]:
        return self._portfolio.copy()

    @property
    def investment_balance(self) -> Decimal:
        return self._investment_balance

    @property
    def total_portfolio_value(self) -> Decimal:
        return sum(
            (asset.get_value() for asset in self._portfolio),
            Decimal("0"),
        )

    def transfer_to_investment(self, amount: Decimal) -> None:
        self._validate_amount(amount)
        self._validate_status()

        if self._balance < amount:
            raise InsufficientFundsError()

        self._balance -= amount
        self._investment_balance += amount

    def transfer_from_investment(self, amount: Decimal) -> None:
        self._validate_amount(amount)
        self._validate_status()

        if self._investment_balance < amount:
            raise InsufficientFundsError("Недостаточно средств на инвестиционном балансе")

        self._investment_balance -= amount
        self._balance += amount

    def buy_asset(self, asset: InvestmentAsset) -> None:
        self._validate_status()

        if not isinstance(asset, InvestmentAsset):
            raise TypeError("Некорректный тип актива")

        self._validate_amount(asset.quantity)
        self._validate_amount(asset.current_price)

        cost = asset.get_value()

        if self._investment_balance < cost:
            raise InsufficientFundsError(
                f"Недостаточно средств для покупки. "
                f"Требуется: {cost} {self._currency}, "
                f"доступно: {self._investment_balance} {self._currency}"
            )

        self._investment_balance -= cost
        self._portfolio.append(asset)

    def sell_asset(self, asset_name: str, quantity: Decimal) -> None:
        self._validate_status()
        self._validate_amount(quantity)

        asset = next(
            (asset for asset in self._portfolio if asset.name == asset_name),
            None,
        )

        if asset is None:
            raise InvalidOperationError(f"Актив {asset_name} не найден в портфеле")

        if asset.quantity < quantity:
            raise InsufficientFundsError(f"Недостаточно актива для продажи. " f"Доступно: {asset.quantity}")

        sale_value = quantity * asset.current_price

        self._investment_balance += sale_value
        asset.quantity -= quantity

        if asset.quantity == 0:
            self._portfolio.remove(asset)

    def update_asset_price(
        self,
        asset_name: str,
        new_price: Decimal,
    ) -> None:
        self._validate_amount(new_price)

        asset = next(
            (asset for asset in self._portfolio if asset.name == asset_name),
            None,
        )

        if asset is not None:
            asset.current_price = new_price

    def project_yearly_growth(
        self,
        growth_rates: dict[str, Decimal],
    ) -> Decimal:
        for asset_type, rate in growth_rates.items():
            AssetType(asset_type)

            if not isinstance(rate, Decimal):
                raise TypeError("Ставка должна иметь тип Decimal")

            if not rate.is_finite():
                raise ValueError("Некорректная ставка доходности")

        total_growth = Decimal("0")

        for asset in self._portfolio:
            if asset.type not in growth_rates:
                raise ValueError(f"Не указана ставка для типа актива {asset.type}")

            rate = growth_rates[asset.type]
            total_growth += asset.get_value() * rate / Decimal("100")

        return total_growth

    def project_portfolio_value_in_year(self, growth_rates: dict[str, Decimal]) -> Decimal:
        return self.total_portfolio_value + self.project_yearly_growth(growth_rates=growth_rates)

    def withdraw(self, amount: Decimal) -> None:
        self._validate_amount(amount)
        self._validate_status()

        if self._balance < amount:
            raise InsufficientFundsError()

        self._balance -= amount

    def get_account_info(self, growth_rates: dict[str, Decimal]) -> str:
        projected_growth = self.project_yearly_growth(growth_rates)

        total_assets = self._balance + self._investment_balance + self.total_portfolio_value

        return "\n".join(
            [
                "Информация об инвестиционном счете:",
                f"Тип счета: {type(self).__name__}",
                f"Владелец: {self._owner}",
                f"Номер счета: ****{self._account_number[-4:]}",
                f"Статус: {self.status}",
                f"Основной баланс: {self._balance} {self._currency}",
                f"Инвестиционный баланс: " f"{self._investment_balance} {self._currency}",
                f"Общая стоимость активов: " f"{self.total_portfolio_value} {self._currency}",
                f"Общие активы: {total_assets} {self._currency}",
                f"Количество активов в портфеле: {len(self._portfolio)}",
                f"Проектируемая годовая доходность: " f"{projected_growth:.2f} {self._currency}",
                f"Валюта: {self._currency}",
            ]
        )

    def __str__(self) -> str:
        return (
            f"{type(self).__name__}, "
            f"Клиент: {self._owner.full_name}, "
            f"Номер счёта: ********{self._account_number[-4:]}, "
            f"Статус счёта: {self.status} | "
            f"Основной: {self._balance} {self._currency} | "
            f"Инвестиции: {self._investment_balance} | "
            f"Активы: {self.total_portfolio_value} "
            f"({len(self._portfolio)} шт.)"
        )
