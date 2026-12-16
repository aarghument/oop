from dataclasses import dataclass, field
from uuid import uuid4

from src.enums import ClientStatus


@dataclass
class Client:
    full_name: str
    age: int
    phone: str
    email: str | None = None

    id: str = field(default_factory=lambda: uuid4().hex[:8])
    status: ClientStatus = field(default=ClientStatus.ACTIVE, init=False)
    accounts: list[str] = field(default_factory=list, init=False)
    failed_attempts: int = field(default=0, init=False)
    is_suspicious: bool = field(default=False, init=False)

    def __post_init__(self):
        if not isinstance(self.age, int):
            raise TypeError("Возраст должен быть целым числом")

        if self.age < 18:
            raise ValueError("Клиент должен быть старше 18 лет или равен 18")

        if not self.full_name.strip():
            raise ValueError("ФИО не может быть пустым")

        if not self.phone.strip():
            raise ValueError("Номер телефона не может быть пустым")

    def __str__(self) -> str:
        return (
            f"{self.full_name} | "
            f"ID: {self.id} | "
            f"Статус: {self.status} | "
            f"Телефон: {self.phone} | "
            f"Количество счетов: {len(self.accounts)}"
        )
