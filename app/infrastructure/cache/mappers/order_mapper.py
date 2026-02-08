from datetime import datetime
from typing import Any
from uuid import UUID

from app.domain.entities import Order, OrderStatus


def order_to_cache_payload(order: Order) -> dict[str, Any]:
    return {
        'id': str(order.id),
        'user_id': order.user_id,
        'items': order.items,
        'total_price': order.total_price,
        'status': order.status.value,
        'created_at': order.created_at.isoformat(),
    }


def order_from_cache_payload(payload: dict[str, Any]) -> Order:
    return Order(
        id=UUID(payload['id']),
        user_id=int(payload['user_id']),
        items=list(payload['items']),
        total_price=float(payload['total_price']),
        status=OrderStatus(payload['status']),
        created_at=datetime.fromisoformat(payload['created_at']),
    )
