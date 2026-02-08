from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid4


@dataclass(slots=True)
class OrderCreated:
    event_id: UUID
    occurred_at: datetime
    order_id: UUID
    user_id: int

    @classmethod
    def new(cls, order_id: UUID, user_id: int) -> 'OrderCreated':
        return cls(
            event_id=uuid4(),
            occurred_at=datetime.now(UTC),
            order_id=order_id,
            user_id=user_id,
        )

    def to_payload(self) -> dict[str, str | int]:
        return {
            'application_event_id': str(self.event_id),
            'occurred_at': self.occurred_at.isoformat(),
            'order_id': str(self.order_id),
            'user_id': self.user_id,
        }
