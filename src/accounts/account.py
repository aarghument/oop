import uuid
from abc import ABC, abstractmethod
from decimal import Decimal

from src.enums import AccountStatus
from src.models.client import Client


class AbstractAccount(ABC):
    def __init__(
        self,
        account_number: str | None,
        owner: Client,
        balance: Decimal = Decimal(0),
        status: AccountStatus = AccountStatus.ACTIVE,
    ):
        self._account_uid = uuid.uuid4()
        self._account_number = account_number
        self._owner: Client = owner
        self._balance: Decimal = balance
        self._status: AccountStatus = status

    @property
    def account_number(self) -> str:
        return self._account_number

    @property
    def balance(self) -> Decimal:
        return self._balance

    @property
    def status(self) -> AccountStatus:
        return self._status

    @status.setter
    def status(self, value) -> None:
        self._status = value

    @property
    def owner(self) -> Client:
        return self._owner

    @abstractmethod
    def deposit(self, amount: Decimal):
        pass

    @abstractmethod
    def withdraw(self, amount: Decimal):
        pass

    @abstractmethod
    def get_account_info(self):
        pass
