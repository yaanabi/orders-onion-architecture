import json
import uuid
from redis.asyncio import Redis

from app.domain.entities import Order
from app.infrastructure.cache.mappers import (
    order_from_cache_payload,
    order_to_cache_payload,
)

# По тз написано 5 минут так что я не добавлял jitter,
# но в реальном проекте надо добавлять jitter чтобы разом кэш не истекал и не долбил по бд
CACHE_TTL_SECONDS = 300


class RedisOrderCache:
    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    @staticmethod
    def _order_key(order_id: uuid.UUID) -> str:
        return f'order:{order_id}'

    async def get(self, order_id: uuid.UUID) -> Order | None:
        data = await self._redis.get(self._order_key(order_id))
        if not data:
            return None
        return order_from_cache_payload(json.loads(data))

    async def set(self, order: Order) -> None:
        payload = json.dumps(order_to_cache_payload(order))
        await self._redis.set(self._order_key(order.id), payload, ex=CACHE_TTL_SECONDS)

    async def delete(self, order_id: uuid.UUID) -> None:
        await self._redis.delete(self._order_key(order_id))
