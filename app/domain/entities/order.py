from dataclasses import dataclass
import enum
from datetime import datetime
from typing import Any, ClassVar
from uuid import UUID

from app.domain.errors import InvalidStatusTransitionError


class OrderStatus(str, enum.Enum):
    PENDING = 'PENDING'
    PAID = 'PAID'
    SHIPPED = 'SHIPPED'
    CANCELED = 'CANCELED'


@dataclass(slots=True)
class Order:
    id: UUID
    user_id: int
    items: list[dict[str, Any]]
    total_price: float
    status: OrderStatus
    created_at: datetime

    _ALLOWED_TRANSITIONS: ClassVar[dict[OrderStatus, set[OrderStatus]]] = {
        OrderStatus.PENDING: {OrderStatus.PAID, OrderStatus.CANCELED},
        OrderStatus.PAID: {OrderStatus.SHIPPED, OrderStatus.CANCELED},
        OrderStatus.SHIPPED: set(),
        OrderStatus.CANCELED: set(),
    }

    @classmethod
    def validate_status_transition(
        cls, current: OrderStatus, target: OrderStatus
    ) -> None:
        if target not in cls._ALLOWED_TRANSITIONS[current]:
            raise InvalidStatusTransitionError(current, target)

    def set_status(self, target: OrderStatus) -> None:
        self.validate_status_transition(self.status, target)
        self.status = target
