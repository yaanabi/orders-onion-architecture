from datetime import datetime
from pydantic import BaseModel, Field
from uuid import UUID
from typing import Any

from app.domain.entities import OrderStatus


class OrderCreate(BaseModel):
    items: list[dict[str, Any]]
    total_price: float = Field(gt=0)


class OrderUpdate(BaseModel):
    status: OrderStatus


class OrderRetrieve(BaseModel):
    id: UUID
    user_id: int
    items: list[dict[str, Any]]
    total_price: float
    status: OrderStatus
    created_at: datetime

    model_config = {'from_attributes': True}
