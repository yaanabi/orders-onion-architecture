from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.errors import RepositoryConflictError
from app.domain.entities import User as DomainUser
from app.infrastructure.db.models import User as UserModel


class SQLAlchemyUserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, user_id: int) -> DomainUser | None:
        result = await self._session.execute(
            select(UserModel).where(UserModel.id == user_id)
        )
        user = result.scalar_one_or_none()
        return (
            DomainUser(
                id=user.id,
                email=user.email,
                hashed_password=user.hashed_password,
                created_at=user.created_at,
            )
            if user is not None
            else None
        )

    async def get_by_email(self, email: str) -> DomainUser | None:
        result = await self._session.execute(
            select(UserModel).where(UserModel.email == email)
        )
        user = result.scalar_one_or_none()
        return (
            DomainUser(
                id=user.id,
                email=user.email,
                hashed_password=user.hashed_password,
                created_at=user.created_at,
            )
            if user is not None
            else None
        )

    async def create(self, email: str, hashed_password: str) -> DomainUser:
        user = UserModel(email=email, hashed_password=hashed_password)
        self._session.add(user)
        try:
            await self._session.flush()
            await self._session.refresh(user)
        except IntegrityError as exc:
            raise RepositoryConflictError('Unable to create user') from exc

        return DomainUser(
            id=user.id,
            email=user.email,
            hashed_password=user.hashed_password,
            created_at=user.created_at,
        )
