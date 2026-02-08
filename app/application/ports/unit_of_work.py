from enum import Enum
from types import TracebackType
from typing import Protocol
from .repositories import OrderRepository, UserRepository, OutboxRepository


class UnitOfWork(Protocol):
    users: UserRepository
    orders: OrderRepository
    outbox: OutboxRepository

    async def __aenter__(self) -> 'UnitOfWork': ...
    async def __aexit__(
        self,
        et: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None: ...


class UoWMode(Enum):
    READ_ONLY = 'read_only'
    READ_WRITE = 'read_write'


class UnitOfWorkFactory(Protocol):
    def __call__(self, mode: UoWMode | None = None) -> UnitOfWork: ...
