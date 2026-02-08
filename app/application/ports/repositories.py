from typing import Any, Protocol
import uuid

from app.application.dto import OutboxRecord
from app.domain.entities import User, Order, OrderStatus


class UserRepository(Protocol):
    """Контракт доступа к пользователям."""

    async def get_by_id(self, user_id: int) -> User | None: ...
    async def get_by_email(self, email: str) -> User | None: ...
    async def create(self, email: str, hashed_password: str) -> User: ...


class OrderRepository(Protocol):
    """Контракт доступа к заказам."""

    async def get_by_id(self, order_id: uuid.UUID) -> Order | None: ...
    async def list_by_user(self, user_id: int) -> list[Order]: ...
    async def create(
        self,
        user_id: int,
        items: list[dict[str, Any]],
        total_price: float,
        status: OrderStatus,
    ) -> Order: ...
    async def update_status(
        self, order_id: uuid.UUID, status: OrderStatus
    ) -> Order: ...


class OutboxRepository(Protocol):
    async def add(self, record: OutboxRecord) -> OutboxRecord: ...
    async def lock_pending(
        self, limit: int, max_retries: int
    ) -> list[OutboxRecord]: ...
    async def mark_sent(self, record: OutboxRecord) -> None: ...
    async def mark_failed(self, record: OutboxRecord, error: str) -> None: ...
