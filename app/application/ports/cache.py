from typing import Protocol
import uuid

from app.domain.entities import Order


class OrderCache(Protocol):
    """Контракт кеша для заказов."""

    async def get(self, order_id: uuid.UUID) -> Order | None: ...
    async def set(self, order: Order) -> None: ...
    async def delete(self, order_id: uuid.UUID) -> None: ...
