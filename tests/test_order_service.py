import unittest
import uuid
from datetime import datetime, UTC

from app.domain.entities import Order, OrderStatus
from app.domain.errors import InvalidStatusTransitionError
from app.application.ports import UoWMode
from app.application.services import OrderService


class _Order:
    def __init__(
        self, user_id: int, items: list[dict], total_price: float, status: OrderStatus
    ) -> None:
        self.id = uuid.uuid4()
        self.user_id = user_id
        self.items = items
        self.total_price = total_price
        self.status = status
        self.created_at = datetime.now(UTC)

    def set_status(self, status: OrderStatus) -> None:
        Order.validate_status_transition(self.status, status)
        self.status = status


class FakeOrderRepository:
    def __init__(self) -> None:
        self.orders: dict[uuid.UUID, _Order] = {}

    async def get_by_id(self, order_id: uuid.UUID):
        return self.orders.get(order_id)

    async def list_by_user(self, user_id: int):
        return [order for order in self.orders.values() if order.user_id == user_id]

    async def create(
        self, user_id: int, items: list[dict], total_price: float, status: OrderStatus
    ):
        order = _Order(
            user_id=user_id, items=items, total_price=total_price, status=status
        )
        self.orders[order.id] = order
        return order

    async def update_status(self, order_id: uuid.UUID, status: OrderStatus):
        order = self.orders.get(order_id)
        if order is None:
            raise LookupError('order not found')
        order.status = status
        return order


class FakeOutboxRepository:
    def __init__(self) -> None:
        self.events: list[object] = []

    async def add(self, record):
        self.events.append(record)
        return record


class FakeCache:
    def __init__(self) -> None:
        self.data: dict[uuid.UUID, object] = {}

    async def get(self, order_id: uuid.UUID):
        return self.data.get(order_id)

    async def set(self, order):
        self.data[order.id] = order

    async def delete(self, order_id: uuid.UUID):
        self.data.pop(order_id, None)


class FakeUow:
    def __init__(
        self,
        orders: FakeOrderRepository,
        outbox: FakeOutboxRepository,
        factory: 'FakeUowFactory',
        read_only: bool,
    ) -> None:
        self.orders = orders
        self.outbox = outbox
        self._factory = factory
        self._read_only = read_only

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        if exc_type is not None:
            self._factory.rollbacks += 1
            return None
        if not self._read_only:
            self._factory.commits += 1
        return None


class FakeUowFactory:
    def __init__(
        self, orders: FakeOrderRepository, outbox: FakeOutboxRepository
    ) -> None:
        self._orders = orders
        self._outbox = outbox
        self.instances = 0
        self.commits = 0
        self.rollbacks = 0

    def __call__(self, mode: UoWMode | None = None) -> FakeUow:
        self.instances += 1
        read_only = mode == UoWMode.READ_ONLY
        return FakeUow(
            orders=self._orders,
            outbox=self._outbox,
            factory=self,
            read_only=read_only,
        )


class OrderServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_create_writes_outbox_and_commits(self) -> None:
        repo = FakeOrderRepository()
        outbox = FakeOutboxRepository()
        cache = FakeCache()
        uow_factory = FakeUowFactory(repo, outbox)
        service = OrderService(cache, uow_factory)

        created = await service.create(10, [{'sku': 'A1', 'qty': 2}], 123.5)

        self.assertEqual(uow_factory.commits, 1)
        self.assertEqual(len(outbox.events), 1)
        self.assertEqual(outbox.events[0].event_type, 'new_order')
        self.assertEqual(str(created.id), outbox.events[0].payload['order_id'])

    async def test_rejects_invalid_transition(self) -> None:
        repo = FakeOrderRepository()
        outbox = FakeOutboxRepository()
        cache = FakeCache()
        uow_factory = FakeUowFactory(repo, outbox)
        service = OrderService(cache, uow_factory)

        created = await service.create(10, [{'sku': 'A1'}], 100)
        await service.update_status(created.id, 10, OrderStatus.PAID)
        await service.update_status(created.id, 10, OrderStatus.SHIPPED)

        with self.assertRaises(InvalidStatusTransitionError):
            await service.update_status(created.id, 10, OrderStatus.PAID)
        self.assertEqual(uow_factory.commits, 3)
