from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID


class OutboxRecordStatus(str, Enum):
    PENDING = 'PENDING'
    SENT = 'SENT'
    FAILED = 'FAILED'


@dataclass(slots=True)
class OutboxRecord:
    id: UUID | None
    event_type: str
    payload: dict[str, Any]
    status: OutboxRecordStatus = OutboxRecordStatus.PENDING
    retry_count: int = 0
    last_error: str | None = None
    created_at: datetime | None = None
    published_at: datetime | None = None
