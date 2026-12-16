from datetime import datetime, timedelta
from decimal import Decimal
from random import Random

from src.enums import TransactionPriority, TransactionType
from src.transactions.transaction import Transaction


class TransactionFactory:

    def __init__(self, accounts, seed: int | None = None):
        if len(accounts) < 2:
            raise ValueError("At least two accounts are required")

        self.accounts = accounts
        self.random = Random(seed)

    def generate_datetime(self) -> datetime:
        start = datetime.now().replace(
            hour=0,
            minute=0,
            second=0,
            microsecond=0,
        )

        return start + timedelta(seconds=self.random.randint(0, 86399))

    def create(self) -> Transaction:
        transaction_type = self.random.choice(list(TransactionType))
        priority = self.random.choice(list(TransactionPriority))
        amount = Decimal(self.random.randint(100, 1000))

        sender, recipient = self.random.sample(self.accounts, 2)

        match transaction_type:
            case TransactionType.DEPOSIT:
                sender = None

            case TransactionType.WITHDRAW:
                recipient = None

        currency = sender.currency if sender else recipient.currency

        return Transaction(
            type=transaction_type,
            amount=amount,
            currency=currency,
            sender=sender.account_number if sender else None,
            recipient=(
                f"EXTERNAL_{self.random.randint(100000, 999999)}"
                if transaction_type == TransactionType.EXTERNAL_TRANSFER
                else recipient.account_number if recipient else None
            ),
            priority=priority,
            created_at=self.generate_datetime(),
        )

    def create_batch(self, count: int = 10) -> list[Transaction]:
        return sorted(
            [self.create() for _ in range(count)],
            key=lambda transaction: transaction.created_at,
        )
