from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal

from src.enums import RiskLevel, TransactionType
from src.transactions.transaction import Transaction


@dataclass
class RiskAssessment:
    level: RiskLevel
    score: int
    reasons: list[str] = field(default_factory=list)

    @property
    def is_blocked(self) -> bool:
        return self.level == RiskLevel.HIGH


class RiskAnalyzer:
    def __init__(
        self,
        large_amount: Decimal = Decimal("100000"),
        frequency_limit: int = 5,
        frequency_window: int = 60,
    ):
        self.large_amount = large_amount
        self.frequency_limit = frequency_limit
        self.frequency_window = frequency_window

        self._history: dict[str, deque[datetime]] = defaultdict(deque)
        self._known_recipients: dict[str, set[str]] = defaultdict(set)

    def analyze(
        self,
        transaction: Transaction,
        client_id: str,
        amount_rub: Decimal,
        now: datetime | None = None,
    ) -> RiskAssessment:

        now = now or datetime.now()

        score = 0
        reasons = []

        if amount_rub >= self.large_amount:
            score += 2
            reasons.append("Крупная сумма транзакции")

        if self._is_frequent(client_id, now):
            score += 2
            reasons.append("Частые транзакции")

        if self._is_new_recipient(transaction, client_id):
            score += 1
            reasons.append("Новый получатель")

        if 0 <= now.hour < 5:
            score += 3
            reasons.append("Ночная транзакция")

        self._history[client_id].append(now)

        return RiskAssessment(
            level=self._get_risk_level(score),
            score=score,
            reasons=reasons,
        )

    def _is_frequent(
        self,
        client_id: str,
        now: datetime,
    ) -> bool:

        history = self._history[client_id]

        threshold = now - timedelta(seconds=self.frequency_window)

        while history and history[0] < threshold:
            history.popleft()

        return len(history) + 1 >= self.frequency_limit

    def _is_new_recipient(
        self,
        transaction: Transaction,
        client_id: str,
    ) -> bool:

        if transaction.type not in (
            TransactionType.TRANSFER,
            TransactionType.EXTERNAL_TRANSFER,
        ):
            return False

        return transaction.recipient not in self._known_recipients[client_id]

    @staticmethod
    def _get_risk_level(score: int) -> RiskLevel:
        if score >= 3:
            return RiskLevel.HIGH

        if score >= 1:
            return RiskLevel.MEDIUM

        return RiskLevel.LOW

    def register_success(
        self,
        transaction: Transaction,
        client_id: str,
    ) -> None:

        if (
            transaction.type
            in (
                TransactionType.TRANSFER,
                TransactionType.EXTERNAL_TRANSFER,
            )
            and transaction.recipient
        ):

            self._known_recipients[client_id].add(transaction.recipient)
