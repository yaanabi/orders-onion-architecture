from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from redis.asyncio import Redis

from app.domain.entities import User
from app.application.ports import (
    OrderCache,
    PasswordHasher,
    TokenAllowlist,
    TokenProvider,
    UnitOfWorkFactory,
    UoWMode,
)
from app.infrastructure.db import uow_factory
from app.infrastructure.cache import RedisOrderCache
from app.infrastructure.security import Argon2PasswordHasher, JoseTokenProvider
from app.infrastructure.token_allowlist import RedisTokenAllowlist
from app.application.services import AuthService
from app.application.services import OrderService
from app.application.use_cases import AuthUseCase, OrdersUseCase
# Это composition root, связывает use-case с инфраструктурными адаптерами через Depends.

oauth2_scheme = OAuth2PasswordBearer(tokenUrl='/token/')
password_hasher = Argon2PasswordHasher()
token_provider = JoseTokenProvider.from_settings()


def get_uow_factory() -> UnitOfWorkFactory:
    return uow_factory


def get_redis(request: Request) -> Redis:
    return request.app.state.redis


def get_order_cache(redis: Redis = Depends(get_redis)) -> OrderCache:
    return RedisOrderCache(redis)


def get_token_allowlist(redis: Redis = Depends(get_redis)) -> TokenAllowlist:
    return RedisTokenAllowlist(redis)


def get_password_hasher() -> PasswordHasher:
    return password_hasher


def get_token_provider() -> TokenProvider:
    return token_provider


def get_auth_use_case(
    allowlist: TokenAllowlist = Depends(get_token_allowlist),
    uow_factory: UnitOfWorkFactory = Depends(get_uow_factory),
    token_prov: TokenProvider = Depends(get_token_provider),
    pass_hasher: PasswordHasher = Depends(get_password_hasher),
) -> AuthUseCase:
    return AuthService(allowlist, uow_factory, token_prov, pass_hasher)


def get_orders_use_case(
    cache: OrderCache = Depends(get_order_cache),
    uow_factory: UnitOfWorkFactory = Depends(get_uow_factory),
) -> OrdersUseCase:
    return OrderService(cache, uow_factory)


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    uow_factory: UnitOfWorkFactory = Depends(get_uow_factory),
    token_provider: TokenProvider = Depends(get_token_provider),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail='Invalid credentials',
        headers={'WWW-Authenticate': 'Bearer'},
    )
    payload = token_provider.decode(token)
    if payload is None or payload.token_type != 'access' or payload.subject is None:
        raise credentials_exception
    try:
        user_id = int(payload.subject)
    except ValueError:
        raise credentials_exception
    async with uow_factory(UoWMode.READ_ONLY) as uow:
        user = await uow.users.get_by_id(user_id)
    if user is None:
        raise credentials_exception
    return user
