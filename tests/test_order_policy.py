import unittest

from app.domain.entities import Order, OrderStatus
from app.domain.errors import InvalidStatusTransitionError


class OrderPolicyTests(unittest.TestCase):
    def test_allows_pending_to_paid(self) -> None:
        Order.validate_status_transition(OrderStatus.PENDING, OrderStatus.PAID)

    def test_rejects_shipped_to_paid(self) -> None:
        with self.assertRaises(InvalidStatusTransitionError):
            Order.validate_status_transition(OrderStatus.SHIPPED, OrderStatus.PAID)
