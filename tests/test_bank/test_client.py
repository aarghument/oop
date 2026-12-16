from contextlib import nullcontext

import pytest

from src.models.client import Client, ClientStatus


class TestClientCreation:

    @pytest.mark.parametrize(
        "age, expectation",
        [
            (18, nullcontext()),
            (25, nullcontext()),
            (65, nullcontext()),
            (17, pytest.raises(ValueError)),
            (0, pytest.raises(ValueError)),
            (-1, pytest.raises(ValueError)),
            ("25", pytest.raises(TypeError)),
        ],
    )
    def test_creation(self, age, expectation):
        with expectation:
            client = Client(
                full_name="Иван Иванов",
                age=age,
                phone="+79990000001",
            )

            assert client.age == age
            assert client.id
            assert client.status == ClientStatus.ACTIVE
            assert client.accounts == []
            assert client.failed_attempts == 0
            assert not client.is_suspicious


class TestBankClients:

    def test_add_client(self, bank, client):
        bank.add_client(client)

        assert client.id in bank.clients
        assert bank.clients[client.id] == client

    def test_add_multiple_clients(self, bank, client, second_client):
        bank.add_client(client)
        bank.add_client(second_client)

        assert len(bank.clients) == 2

    def test_add_duplicate_client(self, bank, client):
        bank.add_client(client)

        with pytest.raises(ValueError):
            bank.add_client(client)

    def test_duplicate_phone(self, bank, client, second_client):
        second_client.phone = client.phone

        bank.add_client(client)

        with pytest.raises(ValueError):
            bank.add_client(second_client)
