from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from uuid import uuid4

from src.enums import (
    Currency,
    TransactionPriority,
    TransactionStatus,
    TransactionType,
)


@dataclass
class Transaction:
    type: TransactionType
    amount: Decimal
    currency: Currency

    sender: str | None = None
    recipient: str | None = None

    priority: TransactionPriority = TransactionPriority.NORMAL
    scheduled_at: datetime | None = None

    id: str = field(default_factory=lambda: uuid4().hex)

    commission: Decimal = field(
        default=Decimal("0"),
        init=False,
    )

    status: TransactionStatus = field(
        default=TransactionStatus.PENDING,
        init=False,
    )

    failure_reason: str | None = field(default=None, init=False)

    attempts: int = field(default=0, init=False)

    errors: list[str] = field(
        default_factory=list,
        init=False,
    )

    created_at: datetime = field(
        default_factory=datetime.now,
        # init=False,
    )

    updated_at: datetime = field(
        default_factory=datetime.now,
        init=False,
    )

    completed_at: datetime | None = field(
        default=None,
        init=False,
    )

    def __post_init__(self):
        if not isinstance(self.amount, Decimal):
            raise TypeError("Сумма должна быть представлена в виде десятичного числа")

        if not self.amount.is_finite() or self.amount <= 0:
            raise ValueError("Сумма должна быть положительным и конечным числом")

        if not isinstance(self.currency, Currency):
            raise TypeError("Недопустимая валюта")

        if not isinstance(self.type, TransactionType):
            raise TypeError("Недопустимый тип транзакции")

        if not isinstance(self.priority, TransactionPriority):
            raise TypeError("Недопустимый тип приоритета транзакции")

        if self.type == TransactionType.DEPOSIT:
            if not self.recipient:
                raise ValueError("Необходимо указать получателя")

        elif self.type == TransactionType.WITHDRAW:
            if not self.sender:
                raise ValueError("Необходимо указать отправителя")

        elif self.type in (
            TransactionType.TRANSFER,
            TransactionType.EXTERNAL_TRANSFER,
        ):
            if not self.sender or not self.recipient:
                raise ValueError("Необходимо указать отправителя и получателя")

            if self.sender == self.recipient:
                raise ValueError("Нельзя перевести деньги на тот же счет")

    @property
    def total_amount(self) -> Decimal:
        return self.amount + self.commission

    @property
    def is_ready(self) -> bool:
        return self.status == TransactionStatus.PENDING and (
            self.scheduled_at is None or self.scheduled_at <= datetime.now()
        )

    def set_status(
        self,
        status: TransactionStatus,
        reason: str | None = None,
    ) -> None:
        self.status = status
        self.failure_reason = reason
        self.updated_at = datetime.now()

        if status == TransactionStatus.COMPLETED:
            self.completed_at = self.updated_at

    def __str__(self) -> str:
        return (
            f"Transaction {self.id} | "
            f"{self.type} | "
            f"{self.amount} {self.currency} | "
            f"Commission: {self.commission} | "
            f"Status: {self.status}"
        )
