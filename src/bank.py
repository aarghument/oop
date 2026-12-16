from datetime import datetime
from decimal import Decimal

from src.accounts.bank_account import BankAccount
from src.accounts.investment_account import InvestmentAccount
from src.enums import AccountStatus
from src.exceptions import InvalidOperationError
from src.models.client import Client, ClientStatus


class Bank:

    def __init__(self, name: str):
        self.name = name
        self._clients: dict[str, Client] = {}
        self._accounts: dict[str, BankAccount] = {}

    @property
    def clients(self) -> dict[str, Client]:
        return self._clients.copy()

    @property
    def accounts(self) -> dict[str, BankAccount]:
        return self._accounts.copy()

    @staticmethod
    def _validate_operation_time(now: datetime | None = None) -> None:
        now = now or datetime.now()

        if 0 <= now.hour < 5:
            raise InvalidOperationError("Операции запрещены с 00:00 до 05:00")

    def _get_client(self, client_id: str) -> Client:
        if client_id not in self._clients:
            raise ValueError("Клиент не найден")

        return self._clients[client_id]

    def _get_account(self, account_id: str) -> BankAccount:
        if account_id not in self._accounts:
            raise ValueError("Счет не найден")

        return self._accounts[account_id]

    def _validate_client_status(self, client: Client) -> None:
        if client.status == ClientStatus.BLOCKED:
            raise InvalidOperationError("Клиент заблокирован")

    def add_client(self, client: Client) -> None:
        if not isinstance(client, Client):
            raise TypeError("Некорректный тип клиента")

        if client.id in self._clients:
            raise ValueError("Клиент уже существует")

        if any(existing.phone == client.phone for existing in self._clients.values()):
            raise ValueError("Номер телефона уже зарегистрирован")

        self._clients[client.id] = client

    def open_account(
        self,
        client_id: str,
        account: BankAccount,
    ) -> None:
        self._validate_operation_time()

        client = self._get_client(client_id)
        self._validate_client_status(client)

        if not isinstance(account, BankAccount):
            raise TypeError("Некорректный тип счета")

        if account._account_number in self._accounts:
            raise ValueError("Счет уже существует")

        self._accounts[account._account_number] = account
        client.accounts.append(account._account_number)

    def close_account(self, account_id: str) -> None:
        self._validate_operation_time()

        account = self._get_account(account_id)

        if account.status == AccountStatus.CLOSED:
            raise InvalidOperationError("Счет уже закрыт")

        if account.balance != 0:
            raise InvalidOperationError("Нельзя закрыть счет с ненулевым балансом")

        if isinstance(account, InvestmentAccount):
            if account.investment_balance != 0 or account.portfolio:
                raise InvalidOperationError("Необходимо вывести инвестиционные средства")

        account.status = AccountStatus.CLOSED

    def freeze_account(self, account_id: str) -> None:
        self._validate_operation_time()

        account = self._get_account(account_id)

        if account.status != AccountStatus.ACTIVE:
            raise InvalidOperationError("Заморозить можно только активный счет")

        account.status = AccountStatus.FROZEN

    def unfreeze_account(self, account_id: str) -> None:
        self._validate_operation_time()

        account = self._get_account(account_id)

        if account.status != AccountStatus.FROZEN:
            raise InvalidOperationError("Разморозить можно только замороженный счет")

        account.status = AccountStatus.ACTIVE

    def authenticate_client(
        self,
        client_id: str,
        phone: str,
    ) -> bool:
        client = self._clients.get(client_id)

        if client is None:
            return False

        if client.status == ClientStatus.BLOCKED:
            return False

        if client.phone == phone:
            client.failed_attempts = 0
            return True

        client.failed_attempts += 1
        client.is_suspicious = True

        if client.failed_attempts >= 3:
            client.status = ClientStatus.BLOCKED

        return False

    def search_accounts(
        self,
        client_id: str | None = None,
        account_id: str | None = None,
        account_type: type[BankAccount] | None = None,
        status=None,
        currency=None,
    ) -> list[BankAccount]:

        accounts = list(self._accounts.values())

        if client_id is not None:
            client = self._get_client(client_id)

            accounts = [account for account in accounts if account._account_number in client.accounts]

        if account_id is not None:
            accounts = [account for account in accounts if account._account_number == account_id]

        if account_type is not None:
            accounts = [account for account in accounts if isinstance(account, account_type)]

        if status is not None:
            accounts = [account for account in accounts if account.status == status]

        if currency is not None:
            accounts = [account for account in accounts if account.currency == currency]

        return accounts

    def deposit(
        self,
        client_id: str,
        account_id: str,
        amount: Decimal,
    ) -> None:
        self._validate_operation_time()

        client = self._get_client(client_id)
        self._validate_client_status(client)

        if account_id not in client.accounts:
            client.is_suspicious = True
            raise InvalidOperationError("Счет не принадлежит клиенту")

        account = self._get_account(account_id)
        account.deposit(amount)

    def withdraw(
        self,
        client_id: str,
        account_id: str,
        amount: Decimal,
    ) -> None:
        self._validate_operation_time()

        client = self._get_client(client_id)
        self._validate_client_status(client)

        if account_id not in client.accounts:
            client.is_suspicious = True
            raise InvalidOperationError("Счет не принадлежит клиенту")

        account = self._get_account(account_id)
        account.withdraw(amount)

    @staticmethod
    def _get_account_total(account: BankAccount) -> Decimal:
        balance = account.balance

        if isinstance(account, InvestmentAccount):
            balance += account.investment_balance + account.total_portfolio_value

        return balance

    def get_total_balance(self, currency) -> Decimal:
        return sum(
            (self._get_account_total(account) for account in self._accounts.values() if account.currency == currency),
            Decimal("0"),
        )

    def get_clients_ranking(
        self,
        currency,
    ) -> list[tuple[Client, Decimal]]:
        ranking = []

        for client in self._clients.values():
            total_balance = sum(
                (
                    self._get_account_total(self._accounts[account_id])
                    for account_id in client.accounts
                    if self._accounts[account_id].currency == currency
                ),
                Decimal("0"),
            )

            ranking.append((client, total_balance))

        return sorted(
            ranking,
            key=lambda item: item[1],
            reverse=True,
        )

    def __str__(self) -> str:
        return f"Банк: {self.name} | " f"Клиентов: {len(self._clients)} | " f"Счетов: {len(self._accounts)}"
