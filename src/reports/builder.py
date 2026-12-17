import csv
import json
from collections import Counter
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import matplotlib

from src.accounts.investment_account import InvestmentAccount

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from src.audit.audit_log import AuditLog
from src.bank import Bank
from src.enums import Currency
from src.transactions.queue import TransactionQueue


class ReportBuilder:
    def __init__(
        self,
        bank: Bank,
        queue: TransactionQueue,
        audit_log: AuditLog,
        output_dir: str = "reports",
    ):
        self.bank = bank
        self.queue = queue
        self.audit_log = audit_log

        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.balance_history: list[dict] = []

    def build_client_report(self, client_id: str) -> dict:
        client = self.bank.clients.get(client_id)

        if client is None:
            raise ValueError("Клиент не найден")

        accounts = self.bank.search_accounts(client_id=client_id)

        account_numbers = set(client.accounts)

        transactions = [
            transaction
            for transaction in self.queue.get_all()
            if transaction.sender in account_numbers or transaction.recipient in account_numbers
        ]

        balances = {}

        for account in accounts:
            currency = account.currency.value

            balances[currency] = balances.get(currency, Decimal("0")) + self._get_account_total_value(account)
        return {
            "generated_at": datetime.now(),
            "client_id": client.id,
            "full_name": client.full_name,
            "status": client.status.value,
            "is_suspicious": client.is_suspicious,
            "accounts_count": len(accounts),
            "balances": balances,
            "accounts": [
                {
                    "account_number": account.account_number,
                    "type": type(account).__name__,
                    "balance": account.balance,
                    "currency": account.currency.value,
                    "status": account.status.value,
                    "investment_balance": (
                        account.investment_balance if isinstance(account, InvestmentAccount) else None
                    ),
                    "portfolio_value": (
                        account.total_portfolio_value if isinstance(account, InvestmentAccount) else None
                    ),
                    "total_value": self._get_account_total_value(account),
                }
                for account in accounts
            ],
            "transactions_count": len(transactions),
            "transactions_by_status": dict(Counter(transaction.status.value for transaction in transactions)),
            "transactions": [self._serialize_transaction(transaction) for transaction in transactions],
            "risk_profile": (self.audit_log.get_client_risk_profile(client_id)),
        }

    def build_bank_report(self) -> dict:
        clients = self.bank.clients.values()
        accounts = self.bank.accounts.values()

        transactions = self.queue.get_all()
        completed = self.queue.get_completed()

        currencies = {account.currency for account in accounts}

        commissions = {}

        for transaction in completed:
            currency = transaction.currency.value

            commissions[currency] = commissions.get(currency, Decimal("0")) + transaction.commission

        return {
            "generated_at": datetime.now(),
            "clients_count": len(clients),
            "accounts_count": len(accounts),
            "suspicious_clients_count": sum(client.is_suspicious for client in clients),
            "total_balances": {currency.value: self.bank.get_total_balance(currency) for currency in currencies},
            "accounts_by_type": dict(Counter(type(account).__name__ for account in accounts)),
            "accounts_by_status": dict(Counter(account.status.value for account in accounts)),
            "transactions_count": len(transactions),
            "completed_count": len(completed),
            "failed_count": len(self.queue.get_failed()),
            "pending_count": len(self.queue.get_pending()),
            "transactions_by_type": dict(Counter(transaction.type.value for transaction in transactions)),
            "transactions_by_status": dict(Counter(transaction.status.value for transaction in transactions)),
            "success_rate": (
                round(
                    len(completed) / len(transactions) * 100,
                    2,
                )
                if transactions
                else 0
            ),
            "total_commissions": commissions,
            "top_clients": {
                currency.value: [
                    {
                        "client_id": client.id,
                        "full_name": client.full_name,
                        "balance": balance,
                    }
                    for client, balance in self.bank.get_clients_ranking(currency)[:3]
                ]
                for currency in currencies
            },
        }

    def build_risk_report(self) -> dict:
        assessments = self.audit_log.filter(event="risk_assessment")

        suspicious = self.audit_log.get_suspicious_operations()

        risk_levels = Counter(entry.details["risk_level"] for entry in assessments)

        risk_reasons = Counter(reason for entry in suspicious for reason in entry.details.get("reasons", []))

        return {
            "generated_at": datetime.now(),
            "assessments_count": len(assessments),
            "suspicious_operations_count": len(suspicious),
            "risk_levels": {
                "LOW": risk_levels["LOW"],
                "MEDIUM": risk_levels["MEDIUM"],
                "HIGH": risk_levels["HIGH"],
            },
            "risk_reasons": dict(risk_reasons),
            "suspicious_operations": [
                {
                    "transaction_id": entry.transaction_id,
                    "client_id": entry.client_id,
                    "timestamp": entry.timestamp,
                    **entry.details,
                }
                for entry in suspicious
            ],
            "client_risk_profiles": [
                {
                    "full_name": client.full_name,
                    **self.audit_log.get_client_risk_profile(client.id),
                }
                for client in self.bank.clients.values()
            ],
            "error_statistics": (self.audit_log.get_error_statistics()),
        }

    @staticmethod
    def _get_account_total_value(account) -> Decimal:
        total = account.balance

        if isinstance(account, InvestmentAccount):
            total += account.investment_balance
            total += account.total_portfolio_value

        return total

    @staticmethod
    def _serialize_transaction(transaction) -> dict:
        return {
            "id": transaction.id,
            "type": transaction.type.value,
            "amount": transaction.amount,
            "currency": transaction.currency.value,
            "commission": transaction.commission,
            "sender": transaction.sender,
            "recipient": transaction.recipient,
            "status": transaction.status.value,
            "priority": transaction.priority.name,
            "attempts": transaction.attempts,
            "failure_reason": transaction.failure_reason,
            "created_at": transaction.created_at,
            "completed_at": transaction.completed_at,
        }

    def record_balance(
        self,
        currency: Currency = Currency.RUB,
        timestamp: datetime | None = None,
    ) -> None:
        self.balance_history.append(
            {
                "timestamp": timestamp or datetime.now(),
                "currency": currency.value,
                "balance": self.bank.get_total_balance(currency),
            }
        )

    def export_to_text(
        self,
        report: dict,
        filename: str = "report.txt",
    ) -> Path:
        path = self.output_dir / filename

        lines = []

        def format_data(data, indent=0):
            prefix = " " * indent

            if isinstance(data, dict):
                for key, value in data.items():
                    if isinstance(value, (dict, list)):
                        lines.append(f"{prefix}{key}:")
                        format_data(value, indent + 4)
                    else:
                        lines.append(f"{prefix}{key}: {value}")

            elif isinstance(data, list):
                for index, value in enumerate(data, start=1):
                    lines.append(f"{prefix}{index}.")
                    format_data(value, indent + 4)

            else:
                lines.append(f"{prefix}{data}")

        format_data(report)

        path.write_text(
            "\n".join(lines),
            encoding="utf-8",
        )

        return path

    def export_to_json(
        self,
        report: dict,
        filename: str = "report.json",
    ) -> Path:
        path = self.output_dir / filename

        with path.open("w", encoding="utf-8") as file:
            json.dump(
                report,
                file,
                ensure_ascii=False,
                indent=4,
                default=str,
            )

        return path

    def export_to_csv(
        self,
        records: list[dict] | dict,
        filename: str = "report.csv",
    ) -> Path:
        path = self.output_dir / filename

        if isinstance(records, dict):
            records = [records]

        if not records:
            path.write_text("", encoding="utf-8")
            return path

        fieldnames = list(dict.fromkeys(key for record in records for key in record))

        with path.open(
            "w",
            encoding="utf-8-sig",
            newline="",
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=fieldnames,
                delimiter=";",
            )

            writer.writeheader()

            for record in records:
                writer.writerow(
                    {
                        key: (
                            json.dumps(
                                value,
                                ensure_ascii=False,
                                default=str,
                            )
                            if isinstance(value, (dict, list))
                            else value
                        )
                        for key, value in record.items()
                    }
                )

        return path

    def export_transactions(
        self,
        filename: str = "transactions.csv",
    ) -> Path:
        records = [self._serialize_transaction(transaction) for transaction in self.queue.get_all()]

        return self.export_to_csv(records, filename)

    @staticmethod
    def _save_figure(fig, path: Path) -> Path:
        try:
            fig.tight_layout()
            fig.savefig(path, dpi=150, bbox_inches="tight")
        finally:
            plt.close(fig)

        return path

    def _plot_transaction_statuses(self, path: Path) -> Path:
        statuses = Counter(transaction.status.value for transaction in self.queue.get_all())

        fig, ax = plt.subplots(figsize=(8, 6))

        if statuses:
            ax.pie(
                list(statuses.values()),
                labels=list(statuses.keys()),
                autopct="%1.1f%%",
                startangle=90,
            )
        else:
            ax.text(
                0.5,
                0.5,
                "No transactions",
                ha="center",
                va="center",
            )

        ax.set_title("Transaction statuses")

        return self._save_figure(fig, path)

    def _plot_client_balances(
        self,
        path: Path,
        currency: Currency,
    ) -> Path:
        ranking = self.bank.get_clients_ranking(currency)

        names = [client.full_name for client, _ in ranking]

        balances = [float(balance) for _, balance in ranking]

        fig, ax = plt.subplots(figsize=(10, 6))

        ax.bar(names, balances)

        ax.set_title("Client balances")
        ax.set_xlabel("Client")
        ax.set_ylabel(currency.value)

        ax.tick_params(axis="x", rotation=30)
        ax.grid(axis="y", alpha=0.3)

        return self._save_figure(fig, path)

    def _plot_risk_levels(self, path: Path) -> Path:
        report = self.build_risk_report()

        levels = report["risk_levels"]

        fig, ax = plt.subplots(figsize=(8, 5))

        ax.bar(
            list(levels.keys()),
            list(levels.values()),
        )

        ax.set_title("Transaction risk levels")
        ax.set_xlabel("Risk level")
        ax.set_ylabel("Assessments count")
        ax.grid(axis="y", alpha=0.3)

        return self._save_figure(fig, path)

    def _plot_balance_history(
        self,
        path: Path,
        currency: Currency,
    ) -> Path:
        history = [entry for entry in self.balance_history if entry["currency"] == currency.value]

        history.sort(key=lambda entry: entry["timestamp"])

        timestamps = [entry["timestamp"] for entry in history]

        balances = [float(entry["balance"]) for entry in history]

        fig, ax = plt.subplots(figsize=(12, 6))

        ax.plot(
            timestamps,
            balances,
            marker="o",
            markersize=3,
        )

        ax.set_title("Bank balance history")
        ax.set_xlabel("Time")
        ax.set_ylabel(currency.value)
        ax.grid(alpha=0.3)

        fig.autofmt_xdate()

        return self._save_figure(fig, path)

    def save_charts(
        self,
        currency: Currency = Currency.RUB,
    ) -> list[Path]:
        charts_dir = self.output_dir / "charts"
        charts_dir.mkdir(parents=True, exist_ok=True)

        return [
            self._plot_transaction_statuses(charts_dir / "transaction_statuses.png"),
            self._plot_client_balances(
                charts_dir / "client_balances.png",
                currency,
            ),
            self._plot_risk_levels(charts_dir / "risk_levels.png"),
            self._plot_balance_history(
                charts_dir / "balance_history.png",
                currency,
            ),
        ]
