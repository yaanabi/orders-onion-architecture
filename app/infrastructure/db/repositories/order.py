import uuid
from typing import Any
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.errors import RepositoryConflictError
from app.domain.entities import Order as DomainOrder, OrderStatus
from app.infrastructure.db.models import Order as OrderModel


class SQLAlchemyOrderRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, order_id: uuid.UUID) -> DomainOrder | None:
        result = await self._session.execute(
            select(OrderModel).where(OrderModel.id == order_id)
        )
        order = result.scalar_one_or_none()
        return self._to_entity(order) if order is not None else None

    async def list_by_user(self, user_id: int) -> list[DomainOrder]:
        result = await self._session.execute(
            select(OrderModel).where(OrderModel.user_id == user_id)
        )
        return [self._to_entity(order) for order in result.scalars().all()]

    async def create(
        self,
        user_id: int,
        items: list[dict[str, Any]],
        total_price: float,
        status: OrderStatus,
    ) -> DomainOrder:
        order = OrderModel(
            user_id=user_id, items=items, total_price=total_price, status=status
        )
        self._session.add(order)
        try:
            await self._session.flush()
            await self._session.refresh(order)
        except IntegrityError as exc:
            raise RepositoryConflictError('Unable to create order') from exc
        return self._to_entity(order)

    async def update_status(
        self, order_id: uuid.UUID, status: OrderStatus
    ) -> DomainOrder:
        result = await self._session.execute(
            update(OrderModel)
            .where(OrderModel.id == order_id)
            .values(status=status.value)
        )
        if result.rowcount == 0:
            raise LookupError('order not found')
        result = await self._session.execute(
            select(OrderModel).where(OrderModel.id == order_id)
        )
        return self._to_entity(result.scalar_one())

    @staticmethod
    def _to_entity(order: OrderModel) -> DomainOrder:
        return DomainOrder(
            id=order.id,
            user_id=order.user_id,
            items=order.items,
            total_price=order.total_price,
            status=order.status,
            created_at=order.created_at,
        )
