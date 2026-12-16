from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

from src.accounts.bank_account import BankAccount
from src.accounts.premium_account import PremiumAccount
from src.audit.audit_log import AuditLog
from src.audit.risk_analyzer import RiskAnalyzer
from src.bank import Bank
from src.enums import (
    AccountStatus,
    AuditLevel,
    ClientStatus,
    Currency,
    RiskLevel,
    TransactionStatus,
    TransactionType,
)
from src.exceptions import (
    HighRiskTransactionError,
    InsufficientFundsError,
    InvalidOperationError,
    TemporaryTransactionError,
)
from src.models import Client
from src.transactions.queue import TransactionQueue
from src.transactions.transaction import Transaction


class TransactionProcessor:
    def __init__(
        self,
        bank: Bank,
        queue: TransactionQueue,
        exchange_rates: dict[tuple[Currency, Currency], Decimal] | None = None,
        external_fee: Decimal = Decimal("1"),
        max_attempts: int = 3,
        retry_delay: int = 5,
        audit_log: AuditLog | None = None,
        risk_analyzer: RiskAnalyzer | None = None,
        simulation_mode: bool = False,
    ):
        self.bank = bank
        self.queue = queue
        self.exchange_rates = exchange_rates or {}

        self.external_fee = external_fee
        self.max_attempts = max_attempts
        self.retry_delay = retry_delay

        self.errors: list[dict] = []

        self.audit_log = audit_log if audit_log is not None else AuditLog()

        self.risk_analyzer = risk_analyzer if risk_analyzer is not None else RiskAnalyzer()

        self.simulation_mode = simulation_mode

    def calculate_commission(
        self,
        transaction: Transaction,
    ) -> Decimal:
        if transaction.type == TransactionType.EXTERNAL_TRANSFER:
            return (transaction.amount * self.external_fee / Decimal("100")).quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP,
            )

        return Decimal("0")

    def convert(
        self,
        amount: Decimal,
        from_currency: Currency,
        to_currency: Currency,
    ) -> Decimal:
        if from_currency == to_currency:
            return amount

        rate = self.exchange_rates.get((from_currency, to_currency))

        if rate is None:
            raise ValueError(f"Обменный курс не найден: " f"{from_currency} -> {to_currency}")

        if not rate.is_finite() or rate <= 0:
            raise ValueError("Неверный обменный курс")

        return (amount * rate).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

    def _get_operation_time(
        self,
        transaction: Transaction,
    ) -> datetime:
        if self.simulation_mode:
            return transaction.created_at

        return datetime.now()

    def _get_transaction_client(
        self,
        transaction: Transaction,
    ) -> Client:
        account_number = transaction.recipient if transaction.type == TransactionType.DEPOSIT else transaction.sender

        account = self._get_account(account_number)

        return account.owner

    def _get_account(
        self,
        account_number: str,
    ) -> BankAccount:
        account = self.bank.accounts.get(account_number)

        if account is None:
            raise ValueError(f"Account {account_number} not found")

        return account

    @staticmethod
    def _validate_account(account: BankAccount) -> None:
        if account.status != AccountStatus.ACTIVE:
            raise InvalidOperationError(f"Аккаунт {account.account_number} не активен")

    def _validate_owner(self, account: BankAccount) -> None:
        for client in self.bank.clients.values():
            if account.account_number in client.accounts:
                if client.status == ClientStatus.BLOCKED:
                    raise InvalidOperationError("Клиент заблокирован")

                return

        raise InvalidOperationError("Владелец аккаунта не найден")

    @staticmethod
    def _validate_currency(
        account: BankAccount,
        transaction: Transaction,
    ) -> None:
        if account.currency != transaction.currency:
            raise ValueError("Несовпадение валюты транзакции")

    @staticmethod
    def _validate_funds(
        account: BankAccount,
        amount: Decimal,
    ) -> None:
        if isinstance(account, PremiumAccount):
            return

        if account.balance < amount:
            raise InsufficientFundsError("Недостаточно средств")

    def _check_risk(
        self,
        transaction: Transaction,
        client: Client,
    ) -> None:
        amount_rub = self.convert(
            transaction.amount,
            transaction.currency,
            Currency.RUB,
        )

        assessment = self.risk_analyzer.analyze(
            transaction=transaction,
            client_id=client.id,
            amount_rub=amount_rub,
            now=self._get_operation_time(transaction),
        )

        details = {
            "risk_level": assessment.level.name,
            "score": assessment.score,
            "reasons": assessment.reasons,
            "amount": str(transaction.amount),
            "currency": transaction.currency.value,
        }

        self.audit_log.log(
            level=AuditLevel.INFO,
            event="risk_assessment",
            message="Выполнена оценка риска транзакции",
            client_id=client.id,
            transaction_id=transaction.id,
            details=details,
        )

        if assessment.level == RiskLevel.LOW:
            return

        client.is_suspicious = True

        self.audit_log.log(
            level=(AuditLevel.CRITICAL if assessment.is_blocked else AuditLevel.WARNING),
            event="suspicious_transaction",
            message="Обнаружена подозрительная транзакция",
            client_id=client.id,
            transaction_id=transaction.id,
            details=details,
        )

        if assessment.is_blocked:
            raise HighRiskTransactionError("Транзакция заблокирована: " + ", ".join(assessment.reasons))

    def _process_deposit(
        self,
        transaction: Transaction,
    ) -> None:
        recipient = self._get_account(transaction.recipient)

        self._validate_account(recipient)
        self._validate_owner(recipient)

        amount = self.convert(
            transaction.amount,
            transaction.currency,
            recipient.currency,
        )

        recipient.deposit(amount)

    def _process_withdraw(
        self,
        transaction: Transaction,
    ) -> None:
        sender = self._get_account(transaction.sender)

        self._validate_account(sender)
        self._validate_owner(sender)
        self._validate_currency(sender, transaction)
        self._validate_funds(sender, transaction.total_amount)

        sender.withdraw(transaction.total_amount)

    def _process_transfer(
        self,
        transaction: Transaction,
    ) -> None:
        sender = self._get_account(transaction.sender)
        recipient = self._get_account(transaction.recipient)

        self._validate_account(sender)
        self._validate_account(recipient)

        self._validate_owner(sender)
        self._validate_owner(recipient)

        self._validate_currency(sender, transaction)
        self._validate_funds(sender, transaction.total_amount)

        converted_amount = self.convert(
            transaction.amount,
            sender.currency,
            recipient.currency,
        )

        if converted_amount <= 0:
            raise ValueError("Converted amount must be positive")

        sender_balance = sender.balance
        recipient_balance = recipient.balance

        try:
            sender.withdraw(transaction.total_amount)
            recipient.deposit(converted_amount)

        except Exception:
            sender._balance = sender_balance
            recipient._balance = recipient_balance
            raise

    def _process_external_transfer(
        self,
        transaction: Transaction,
    ) -> None:
        sender = self._get_account(transaction.sender)

        self._validate_account(sender)
        self._validate_owner(sender)
        self._validate_currency(sender, transaction)
        self._validate_funds(sender, transaction.total_amount)

        sender.withdraw(transaction.total_amount)

    def _execute(self, transaction: Transaction) -> None:
        handlers = {
            TransactionType.DEPOSIT: self._process_deposit,
            TransactionType.WITHDRAW: self._process_withdraw,
            TransactionType.TRANSFER: self._process_transfer,
            TransactionType.EXTERNAL_TRANSFER: self._process_external_transfer,
        }

        transaction.commission = self.calculate_commission(transaction)

        handlers[transaction.type](transaction)

    def _record_error(
        self,
        transaction: Transaction,
        error: Exception,
        client: Client | None = None,
    ) -> None:
        transaction.errors.append(str(error))

        error_data = {
            "transaction_id": transaction.id,
            "attempt": transaction.attempts,
            "error_type": type(error).__name__,
            "message": str(error),
            "timestamp": datetime.now(),
        }

        self.errors.append(error_data)

        self.audit_log.log(
            level=(
                AuditLevel.WARNING
                if isinstance(error, TemporaryTransactionError) and transaction.attempts < self.max_attempts
                else AuditLevel.ERROR
            ),
            event="transaction_error",
            message=str(error),
            client_id=client.id if client else None,
            transaction_id=transaction.id,
            details=error_data,
        )

    def process(self, transaction: Transaction) -> None:
        if transaction.status != TransactionStatus.PROCESSING:
            raise InvalidOperationError("Транзакция не готова к обработке")

        transaction.attempts += 1

        client = None

        try:

            client = self._get_transaction_client(transaction)

            self._check_risk(transaction, client)

            self.bank._validate_operation_time(self._get_operation_time(transaction))

            self._execute(transaction)

        except TemporaryTransactionError as error:
            self._record_error(transaction, error, client)

            if transaction.attempts < self.max_attempts:
                transaction.scheduled_at = datetime.now() + timedelta(seconds=self.retry_delay)

                transaction.set_status(
                    TransactionStatus.PENDING,
                    str(error),
                )

            else:
                transaction.set_status(
                    TransactionStatus.FAILED,
                    str(error),
                )

        except Exception as error:
            transaction.set_status(
                TransactionStatus.FAILED,
                str(error),
            )

            self._record_error(transaction, error, client)

        else:
            transaction.set_status(TransactionStatus.COMPLETED)

            self.risk_analyzer.register_success(
                transaction,
                client.id,
            )

            self.audit_log.log(
                level=AuditLevel.INFO,
                event="transaction_completed",
                message="Транзакция успешно выполнена",
                client_id=client.id,
                transaction_id=transaction.id,
                details={
                    "amount": str(transaction.amount),
                    "currency": transaction.currency.value,
                    "commission": str(transaction.commission),
                    "attempts": transaction.attempts,
                },
            )

    def process_next(self) -> Transaction | None:
        transaction = self.queue.get_next()

        if transaction is None:
            return None

        self.process(transaction)

        return transaction

    def process_all(self) -> list[Transaction]:
        processed = []

        while True:
            transaction = self.process_next()

            if transaction is None:
                break

            processed.append(transaction)

        return processed
