import pytest

from src.models.client import ClientStatus


class TestAuthentication:

    def test_successful_authentication(
        self,
        bank,
        registered_client,
    ):
        assert bank.authenticate_client(
            registered_client.id,
            registered_client.phone,
        )

        assert registered_client.failed_attempts == 0

    def test_invalid_phone(self, bank, registered_client):
        assert not bank.authenticate_client(
            registered_client.id,
            "invalid",
        )

        assert registered_client.failed_attempts == 1
        assert registered_client.is_suspicious
        assert registered_client.status == ClientStatus.ACTIVE

    @pytest.mark.parametrize("attempts", [1, 2, 3])
    def test_failed_attempts(
        self,
        bank,
        registered_client,
        attempts,
    ):
        for _ in range(attempts):
            assert not bank.authenticate_client(
                registered_client.id,
                "invalid",
            )

        assert registered_client.failed_attempts == attempts

        expected_status = ClientStatus.BLOCKED if attempts >= 3 else ClientStatus.ACTIVE

        assert registered_client.status == expected_status

    def test_blocked_client(self, bank, registered_client):
        for _ in range(3):
            bank.authenticate_client(
                registered_client.id,
                "invalid",
            )

        assert not bank.authenticate_client(
            registered_client.id,
            registered_client.phone,
        )

    def test_reset_failed_attempts(self, bank, registered_client):
        for _ in range(2):
            bank.authenticate_client(
                registered_client.id,
                "invalid",
            )

        assert bank.authenticate_client(
            registered_client.id,
            registered_client.phone,
        )

        assert registered_client.failed_attempts == 0
        assert registered_client.status == ClientStatus.ACTIVE

    def test_unknown_client(self, bank):
        assert not bank.authenticate_client(
            "unknown",
            "+79990000001",
        )
