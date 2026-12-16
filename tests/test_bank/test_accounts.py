from decimal import Decimal

import pytest

from src.enums import Currency
from src.exceptions import InvalidOperationError


class TestBankAccounts:

    def test_open_account(
        self,
        bank,
        registered_client,
        account,
    ):
        bank.open_account(registered_client.id, account)

        assert account._account_number in bank.accounts
        assert account._account_number in registered_client.accounts

    def test_open_duplicate_account(
        self,
        bank,
        registered_client,
        opened_account,
    ):
        with pytest.raises(ValueError):
            bank.open_account(
                registered_client.id,
                opened_account,
            )

    def test_open_account_unknown_client(self, bank, account):
        with pytest.raises(ValueError):
            bank.open_account("unknown", account)

    def test_freeze_account(self, bank, opened_account):
        bank.freeze_account(opened_account._account_number)

        assert opened_account.status == "frozen"

    def test_unfreeze_account(self, bank, opened_account):
        bank.freeze_account(opened_account._account_number)
        bank.unfreeze_account(opened_account._account_number)

        assert opened_account.status == "active"

    def test_close_account(self, bank, opened_account):
        opened_account.withdraw(opened_account.balance)

        bank.close_account(opened_account._account_number)

        assert opened_account.status == "closed"

    def test_close_account_with_balance(self, bank, opened_account):
        with pytest.raises(InvalidOperationError):
            bank.close_account(opened_account._account_number)

    def test_search_by_client(
        self,
        bank,
        registered_client,
        opened_account,
    ):
        accounts = bank.search_accounts(
            client_id=registered_client.id,
        )

        assert accounts == [opened_account]

    def test_search_by_id(self, bank, opened_account):
        accounts = bank.search_accounts(
            account_id=opened_account._account_number,
        )

        assert accounts == [opened_account]

    def test_search_by_status(self, bank, opened_account):
        bank.freeze_account(opened_account._account_number)

        assert bank.search_accounts(status="frozen") == [opened_account]

        assert bank.search_accounts(status="active") == []

    def test_total_balance(self, bank, opened_account):
        assert bank.get_total_balance(Currency.RUB) == Decimal("10000")

    def test_clients_ranking(
        self,
        bank,
        registered_client,
        second_client,
        opened_account,
    ):
        bank.add_client(second_client)

        ranking = bank.get_clients_ranking(Currency.RUB)

        assert ranking == [
            (registered_client, Decimal("10000")),
            (second_client, Decimal("0")),
        ]
