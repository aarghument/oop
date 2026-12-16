from contextlib import nullcontext
from datetime import datetime
from decimal import Decimal
from unittest.mock import patch

import pytest

from src.bank import Bank
from src.exceptions import InvalidOperationError
from src.models.client import ClientStatus


class TestBankSecurity:
    @pytest.mark.parametrize(
        "operation",
        ["deposit", "withdraw"],
    )
    def test_blocked_client_operations(
        self,
        bank,
        registered_client,
        opened_account,
        operation,
    ):
        registered_client.status = ClientStatus.BLOCKED

        method = getattr(bank, operation)

        with pytest.raises(InvalidOperationError):
            method(
                registered_client.id,
                opened_account._account_number,
                Decimal("100"),
            )

        assert opened_account.balance == Decimal("10000")

    @pytest.mark.parametrize(
        "operation",
        ["deposit", "withdraw"],
    )
    def test_foreign_account_operation(
        self,
        bank,
        second_client,
        opened_account,
        operation,
    ):
        bank.add_client(second_client)

        method = getattr(bank, operation)

        with pytest.raises(InvalidOperationError):
            method(
                second_client.id,
                opened_account._account_number,
                Decimal("100"),
            )

        assert second_client.is_suspicious
        assert opened_account.balance == Decimal("10000")


class TestOperationTime:

    @pytest.fixture(autouse=True)
    def restore_time_validation(self, monkeypatch):
        monkeypatch.undo()

    @pytest.mark.parametrize(
        "hour, minute, expectation",
        [
            (0, 0, pytest.raises(InvalidOperationError)),
            (1, 0, pytest.raises(InvalidOperationError)),
            (4, 59, pytest.raises(InvalidOperationError)),
            (5, 0, nullcontext()),
            (12, 0, nullcontext()),
            (23, 59, nullcontext()),
        ],
    )
    def test_operation_time(self, hour, minute, expectation):
        with patch("src.bank.datetime") as mocked_datetime:

            mocked_datetime.now.return_value = datetime(2026, 12, 13, hour, minute)

            with expectation:
                Bank._validate_operation_time()
