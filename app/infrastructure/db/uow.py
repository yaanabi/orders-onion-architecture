from typing import Any

from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession

from app.application.ports import UoWMode, UnitOfWork
from app.infrastructure.db.repositories import (
    SQLAlchemyUserRepository,
    SQLAlchemyOrderRepository,
    SQLAlchemyOutboxRepository,
)
from app.infrastructure.db.session import AsyncSessionLocal


class SQLAlchemyUnitOfWork:
    """Связывает репозитории с SQLAlchemy-сессией, чтобы все репо работали с одной сессией"""

    def __init__(
        self, session_factory: async_sessionmaker[AsyncSession | Any], read_only=False
    ) -> None:
        self._session_factory = session_factory
        self.read_only = read_only

        self.session: AsyncSession | None = None
        self.users: SQLAlchemyUserRepository | None = None
        self.orders: SQLAlchemyOrderRepository | None = None
        self.outbox: SQLAlchemyOutboxRepository | None = None

    async def __aenter__(self) -> 'SQLAlchemyUnitOfWork':
        self.session = self._session_factory()
        self.users = SQLAlchemyUserRepository(self.session)
        self.orders = SQLAlchemyOrderRepository(self.session)
        self.outbox = SQLAlchemyOutboxRepository(self.session)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        try:
            if exc_type is None:
                if not self.read_only:
                    # В write-режиме фиксируем изменения
                    try:
                        await self.session.commit()
                    except Exception:
                        # Откатываем частично записанные изменения перед пробросом ошибки.
                        await self.session.rollback()
                        raise
            else:
                await self.session.rollback()
        finally:
            await self.session.close()
            self.session = None
            self.users = None
            self.orders = None
            self.outbox = None


def uow_factory(mode: UoWMode | None = None) -> UnitOfWork:
    read_only = True if mode == UoWMode.READ_ONLY else False
    return SQLAlchemyUnitOfWork(AsyncSessionLocal, read_only)
