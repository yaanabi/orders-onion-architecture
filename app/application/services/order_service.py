import uuid
import logging
from typing import Any

from app.application.dto import OutboxRecord
from app.application.events import OrderCreated
from app.application.ports import OrderCache, UnitOfWorkFactory, UoWMode
from app.domain.entities import Order, OrderStatus
from app.application.errors import (
    AccessDeniedError,
    ConflictError,
    NotFoundError,
    RepositoryConflictError,
)
from app.application.use_cases import OrdersUseCase

logger = logging.getLogger(__name__)


class OrderService(OrdersUseCase):
    def __init__(
        self,
        cache: OrderCache,
        uow_factory: UnitOfWorkFactory,
    ) -> None:
        self._cache = cache
        self._uow_factory = uow_factory

    async def _get_for_user(
        self,
        order_id: uuid.UUID,
        user_id: int,
        use_cache: bool = True,
    ) -> Order:
        if use_cache:
            cached = await self._cache.get(order_id)
            if cached:
                if cached.user_id != user_id:
                    raise AccessDeniedError()
                return cached
        async with self._uow_factory(UoWMode.READ_ONLY) as uow:
            order = await uow.orders.get_by_id(order_id)

        if not order:
            raise NotFoundError()
        if order.user_id != user_id:
            raise AccessDeniedError()

        if use_cache:
            await self._cache.set(order)
        return order

    async def create(
        self, user_id: int, items: list[dict[str, Any]], total_price: float
    ) -> Order:
        async with self._uow_factory() as uow:
            try:
                order = await uow.orders.create(
                    user_id=user_id,
                    items=items,
                    total_price=total_price,
                    status=OrderStatus.PENDING,
                )
                event = OrderCreated.new(order.id, user_id)
                await uow.outbox.add(
                    OutboxRecord(
                        id=None,
                        event_type='new_order',
                        payload=event.to_payload(),
                    )
                )
            except RepositoryConflictError as exc:
                raise ConflictError(detail='Unable to create order') from exc

        try:
            await self._cache.set(order)
        except Exception as exc:
            logger.exception(
                f'Failed to write order {order.id} to cache(err: {str(exc)})'
            )
        return order

    async def get(self, order_id: uuid.UUID, user_id: int) -> Order:
        return await self._get_for_user(order_id, user_id, use_cache=True)

    async def update_status(
        self, order_id: uuid.UUID, user_id: int, status: OrderStatus
    ) -> Order:
        current = await self._get_for_user(order_id, user_id, use_cache=False)
        current.set_status(status)
        async with self._uow_factory() as uow:
            try:
                updated = await uow.orders.update_status(order_id, current.status)
            except LookupError:
                raise NotFoundError()
        try:
            await self._cache.set(updated)
        except Exception as exc:
            logger.exception(
                f'Failed to refresh order {order_id} to cache(err: {str(exc)})'
            )
        return updated

    async def list_user_orders(self, user_id: int) -> list[Order]:
        async with self._uow_factory(UoWMode.READ_ONLY) as uow:
            return await uow.orders.list_by_user(user_id)
