from typing import Any, Protocol
from uuid import UUID

from app.domain.entities import Order, OrderStatus


class OrdersUseCase(Protocol):
    async def create(
        self, user_id: int, items: list[dict[str, Any]], total_price: float
    ) -> Order: ...
    async def get(self, order_id: UUID, user_id: int) -> Order: ...
    async def update_status(
        self, order_id: UUID, user_id: int, status: OrderStatus
    ) -> Order: ...
    async def list_user_orders(self, user_id: int) -> list[Order]: ...
