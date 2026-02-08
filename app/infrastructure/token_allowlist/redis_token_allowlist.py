from redis.asyncio import Redis


def _allow_key(jti: str) -> str:
    return f'rt:allow:{jti}'


class RedisTokenAllowlist:
    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    async def allow(self, jti: str, user_id: int, ttl_seconds: int) -> None:
        await self._redis.set(_allow_key(jti), str(user_id), ex=ttl_seconds)

    async def get_user_id(self, jti: str) -> int | None:
        value = await self._redis.get(_allow_key(jti))
        return int(value) if value is not None else None

    async def revoke(self, jti: str) -> None:
        await self._redis.delete(_allow_key(jti))
