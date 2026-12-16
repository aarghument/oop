import json
from collections import Counter
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from src.enums import AuditLevel


@dataclass
class AuditEntry:
    level: AuditLevel
    event: str
    message: str

    client_id: str | None = None
    transaction_id: str | None = None

    details: dict = field(default_factory=dict)

    id: str = field(default_factory=lambda: uuid4().hex)
    timestamp: datetime = field(default_factory=datetime.now)


class AuditLog:
    def __init__(self, file_path: str = "logs/audit.jsonl"):
        self.file_path = Path(file_path)
        self.file_path.parent.mkdir(parents=True, exist_ok=True)

        self._entries: list[AuditEntry] = []

    @property
    def entries(self) -> list[AuditEntry]:
        return self._entries.copy()

    def log(
        self,
        level: AuditLevel,
        event: str,
        message: str,
        client_id: str | None = None,
        transaction_id: str | None = None,
        details: dict | None = None,
    ) -> AuditEntry:

        entry = AuditEntry(
            level=level,
            event=event,
            message=message,
            client_id=client_id,
            transaction_id=transaction_id,
            details=details or {},
        )

        with self.file_path.open("a", encoding="utf-8") as file:
            file.write(
                json.dumps(
                    asdict(entry),
                    ensure_ascii=False,
                    default=str,
                )
                + "\n"
            )

        self._entries.append(entry)

        return entry

    def filter(
        self,
        level: AuditLevel | None = None,
        event: str | None = None,
        client_id: str | None = None,
        transaction_id: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> list[AuditEntry]:

        return [
            entry
            for entry in self._entries
            if (level is None or entry.level == level)
            and (event is None or entry.event == event)
            and (client_id is None or entry.client_id == client_id)
            and (transaction_id is None or entry.transaction_id == transaction_id)
            and (start_date is None or entry.timestamp >= start_date)
            and (end_date is None or entry.timestamp <= end_date)
        ]

    def get_suspicious_operations(self) -> list[AuditEntry]:
        return self.filter(event="suspicious_transaction")

    def get_error_statistics(self) -> dict:
        errors = [
            entry
            for entry in self._entries
            if entry.level
            in (
                AuditLevel.ERROR,
                AuditLevel.CRITICAL,
            )
        ]

        return {
            "total": len(errors),
            "by_level": dict(Counter(entry.level.value for entry in errors)),
            "by_event": dict(Counter(entry.event for entry in errors)),
        }

    def get_client_risk_profile(self, client_id: str) -> dict:
        entries = self.filter(
            client_id=client_id,
            event="risk_assessment",
        )

        levels = Counter(entry.details["risk_level"] for entry in entries)

        return {
            "client_id": client_id,
            "total_transactions": len(entries),
            "low_risk": levels["LOW"],
            "medium_risk": levels["MEDIUM"],
            "high_risk": levels["HIGH"],
            "risk_level": ("HIGH" if levels["HIGH"] else "MEDIUM" if levels["MEDIUM"] else "LOW"),
        }

    def clear(self) -> None:
        self.file_path.write_text("", encoding="utf-8")
        self._entries.clear()
