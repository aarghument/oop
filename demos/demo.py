from collections import Counter
from decimal import Decimal
from pprint import pprint

from src.transactions.transaction_factory import TransactionFactory
from src.accounts.bank_account import BankAccount
from src.accounts.premium_account import PremiumAccount
from src.accounts.savings_account import SavingsAccount
from src.audit.audit_log import AuditLog
from src.audit.risk_analyzer import RiskAnalyzer
from src.bank import Bank
from src.enums import Currency, TransactionPriority, TransactionType
from src.models.client import Client
from src.reports.builder import ReportBuilder
from src.transactions.processor import TransactionProcessor
from src.transactions.queue import TransactionQueue
from src.transactions.transaction import Transaction


def initialize_bank():
    bank = Bank("Demo Bank")

    names = [
        "Иван Иванов",
        "Петр Петров",
        "Анна Смирнова",
        "Мария Соколова",
        "Алексей Волков",
        "Елена Морозова",
    ]

    clients = []
    accounts = []

    for index, name in enumerate(names, start=1):
        client = Client(
            full_name=name,
            age=25 + index,
            phone=f"+799900000{index:02d}",
        )

        bank.add_client(client)
        clients.append(client)

        account = BankAccount(
            owner=client,
            currency=Currency.RUB,
            balance=Decimal("100000") * index,
        )

        if index % 2 == 0:
            additional_account = PremiumAccount(
                owner=client,
                currency=Currency.RUB,
                balance=Decimal("50000"),
                overdraft_limit=Decimal("10000"),
                fee=Decimal("50"),
            )
        else:
            additional_account = SavingsAccount(
                owner=client,
                currency=Currency.RUB,
                balance=Decimal("50000"),
                min_balance=Decimal("10000"),
            )

        for account_item in (account, additional_account):
            bank.open_account(client.id, account_item)
            accounts.append(account_item)

    return bank, clients, accounts


def generate_transactions(accounts):
    factory = TransactionFactory(accounts, seed=42)

    transactions = factory.create_batch(30)

    # Недостаточно средств
    for account in accounts[:3]:
        transactions.append(
            Transaction(
                type=TransactionType.WITHDRAW,
                amount=Decimal("10000000"),
                currency=account.currency,
                sender=account.account_number,
            )
        )

    # Несуществующие счета
    for index in range(2):
        transactions.append(
            Transaction(
                type=TransactionType.TRANSFER,
                amount=Decimal("1000"),
                currency=Currency.RUB,
                sender=accounts[0].account_number,
                recipient=f"INVALID_ACCOUNT_{index}",
            )
        )

    # Крупные переводы новым получателям
    for index in range(3):
        transactions.append(
            Transaction(
                type=TransactionType.EXTERNAL_TRANSFER,
                amount=Decimal("150000"),
                currency=Currency.RUB,
                sender=accounts[2].account_number,
                recipient=f"NEW_ACCOUNT_{index}",
            )
        )

    # Дополнительные частые операции
    for _ in range(2):
        transactions.append(
            Transaction(
                type=TransactionType.WITHDRAW,
                amount=Decimal("100"),
                currency=Currency.RUB,
                sender=accounts[0].account_number,
            )
        )

    return transactions


def fill_queue(queue, transactions):
    print("\n=== ДОБАВЛЕНИЕ В ОЧЕРЕДЬ ===")

    for index, transaction in enumerate(transactions, start=1):
        queue.add(transaction)

        print(
            f"[QUEUE] {index:02d} | "
            f"{transaction.id[:8]} | "
            f"{transaction.type.value} | "
            f"{transaction.amount} {transaction.currency.value} | "
            f"Priority: {transaction.priority.name}"
        )

    print(f"\nРазмер очереди: {len(queue)}")


def process_transactions(
    processor,
    report_builder: ReportBuilder,
):
    print("\n=== ОБРАБОТКА ТРАНЗАКЦИЙ ===")

    processed = []

    report_builder.record_balance()

    while True:
        transaction = processor.process_next()

        if transaction is None:
            break

        processed.append(transaction)

        report_builder.record_balance()

        print(
            f"[{transaction.status.name}] "
            f"{transaction.id[:8]} | "
            f"{transaction.type.value} | "
            f"{transaction.amount} "
            f"{transaction.currency.value}"
        )

        if transaction.failure_reason:
            print(f"Причина: {transaction.failure_reason}")

    return processed


def show_client_accounts(bank, client):
    print(f"\n=== СЧЕТА КЛИЕНТА: {client.full_name} ===")

    accounts = bank.search_accounts(client_id=client.id)

    for account in accounts:
        print(
            f"Номер: {account.account_number}\n"
            f"Тип: {type(account).__name__}\n"
            f"Баланс: {account.balance} {account.currency.value}\n"
            f"Статус: {account.status.value}\n"
        )


def show_client_history(queue, client):
    print(f"\n=== ИСТОРИЯ: {client.full_name} ===")

    account_numbers = set(client.accounts)

    transactions = [
        transaction
        for transaction in queue.get_all()
        if transaction.sender in account_numbers or transaction.recipient in account_numbers
    ]

    transactions.sort(key=lambda transaction: transaction.created_at)

    for transaction in transactions:
        print(
            f"{transaction.created_at:%H:%M:%S} | "
            f"{transaction.type.value} | "
            f"{transaction.amount} {transaction.currency.value} | "
            f"{transaction.status.value}"
        )

        if transaction.failure_reason:
            print(f"  Причина: {transaction.failure_reason}")

    print(f"\nВсего операций: {len(transactions)}")


def show_suspicious_operations(audit_log, bank):
    print("\n=== ПОДОЗРИТЕЛЬНЫЕ ОПЕРАЦИИ ===")

    entries = audit_log.get_suspicious_operations()

    for entry in entries:
        client = bank.clients.get(entry.client_id)

        print(
            f"\nТранзакция: {entry.transaction_id[:8]}\n"
            f"Клиент: {client.full_name if client else 'Unknown'}\n"
            f"Риск: {entry.details['risk_level']}\n"
            f"Баллы: {entry.details['score']}\n"
            f"Причины: {', '.join(entry.details['reasons'])}"
        )

    print(f"\nВсего подозрительных операций: {len(entries)}")


def show_client_risk_profile(audit_log, client):
    print(f"\n=== РИСК-ПРОФИЛЬ: {client.full_name} ===")

    pprint(audit_log.get_client_risk_profile(client.id))

    print(f"Подозрительный клиент: {client.is_suspicious}")


def show_top_clients(bank):
    print("\n=== ТОП-3 КЛИЕНТОВ ===")

    ranking = bank.get_clients_ranking(Currency.RUB)

    for index, (client, balance) in enumerate(
        ranking[:3],
        start=1,
    ):
        print(f"{index}. {client.full_name}: " f"{balance:,.2f} RUB")


def show_transaction_statistics(queue):
    print("\n=== СТАТИСТИКА ТРАНЗАКЦИЙ ===")

    transactions = queue.get_all()
    completed = queue.get_completed()

    by_status = Counter(transaction.status.value for transaction in transactions)

    by_type = Counter(transaction.type.value for transaction in transactions)

    total_commission = sum(
        (transaction.commission for transaction in completed),
        Decimal("0"),
    )

    success_rate = len(completed) / len(transactions) * 100 if transactions else 0

    print(f"Всего: {len(transactions)}")
    print(f"Выполнено: {len(completed)}")
    print(f"Отклонено: {len(queue.get_failed())}")
    print(f"Ожидают: {len(queue.get_pending())}")
    print(f"Успешность: {success_rate:.2f}%")
    print(f"Комиссии процессора: {total_commission} RUB")

    print("\nПо статусам:")
    pprint(dict(by_status))

    print("\nПо типам:")
    pprint(dict(by_type))


def show_bank_statistics(bank):
    print("\n=== СТАТИСТИКА БАНКА ===")

    suspicious_clients = [client for client in bank.clients.values() if client.is_suspicious]

    total_balance = bank.get_total_balance(Currency.RUB)

    print(f"Клиентов: {len(bank.clients)}")
    print(f"Счетов: {len(bank.accounts)}")
    print(f"Подозрительных клиентов: {len(suspicious_clients)}")
    print(f"Общий баланс: {total_balance:,.2f} RUB")


def show_audit_statistics(audit_log):
    print("\n=== СТАТИСТИКА АУДИТА ===")

    print(f"Записей в журнале: {len(audit_log.entries)}")
    print(f"Файл журнала: {audit_log.file_path}")

    print("\nСтатистика ошибок:")
    pprint(audit_log.get_error_statistics())


def generate_reports(report_builder, clients):
    print("\n=== ГЕНЕРАЦИЯ ОТЧЁТОВ ===")

    bank_report = report_builder.build_bank_report()
    risk_report = report_builder.build_risk_report()

    reports = {
        "bank_report": bank_report,
        "risk_report": risk_report,
    }

    for client in clients:
        reports[f"client_{client.id}"] = report_builder.build_client_report(client.id)

    for name, report in reports.items():
        paths = [
            report_builder.export_to_json(
                report,
                f"{name}.json",
            ),
            report_builder.export_to_csv(
                report,
                f"{name}.csv",
            ),
        ]

        for path in paths:
            print(f"[REPORT] {path}")

    path = report_builder.export_transactions()
    print(f"[CSV] {path}")

    report_builder.export_to_csv(
        risk_report["suspicious_operations"],
        "suspicious_operations.csv",
    )

    report_builder.export_to_csv(
        risk_report["client_risk_profiles"],
        "client_risk_profiles.csv",
    )

    report_builder.export_to_csv(
        report_builder.balance_history,
        "balance_history.csv",
    )

    print("\n=== СОХРАНЕНИЕ ГРАФИКОВ ===")

    for path in report_builder.save_charts():
        print(f"[CHART] {path}")


def main():
    bank, clients, accounts = initialize_bank()

    audit_log = AuditLog("logs/demo_audit.jsonl")

    risk_analyzer = RiskAnalyzer(
        large_amount=Decimal("100000"),
        frequency_limit=5,
        frequency_window=60,
    )

    queue = TransactionQueue()

    processor = TransactionProcessor(
        bank=bank,
        queue=queue,
        audit_log=audit_log,
        risk_analyzer=risk_analyzer,
        simulation_mode=True,
    )

    report_builder = ReportBuilder(
        bank=bank,
        queue=queue,
        audit_log=audit_log,
        output_dir="reports",
    )

    transactions = generate_transactions(accounts)

    for transaction in transactions:
        transaction.priority = TransactionPriority.NORMAL

    fill_queue(queue, transactions)

    process_transactions(
        processor,
        report_builder,
    )

    show_client_accounts(bank, clients[0])
    show_client_history(queue, clients[0])
    show_suspicious_operations(audit_log, bank)

    show_top_clients(bank)
    show_transaction_statistics(queue)
    show_bank_statistics(bank)

    generate_reports(report_builder, clients)


if __name__ == "__main__":
    main()
