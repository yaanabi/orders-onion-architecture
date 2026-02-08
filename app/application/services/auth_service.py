from datetime import datetime, UTC

from app.domain.entities import User
from app.application.ports import (
    PasswordHasher,
    TokenAllowlist,
    TokenProvider,
    UnitOfWorkFactory,
    UoWMode,
)
from app.application.dto import TokenPairDTO
from app.application.errors import AuthError, ConflictError, RepositoryConflictError


def _refresh_ttl_seconds(expire_at: datetime) -> int:
    ttl = int((expire_at - datetime.now(UTC)).total_seconds())
    return max(ttl, 1)


class AuthService:
    def __init__(
        self,
        allowlist: TokenAllowlist,
        uow_factory: UnitOfWorkFactory,
        token_provider: TokenProvider,
        password_hasher: PasswordHasher,
    ) -> None:
        self._allowlist = allowlist
        self._uow_factory = uow_factory
        self._token_provider = token_provider
        self._password_hasher = password_hasher

    async def register(self, email: str, password: str) -> User:
        async with self._uow_factory() as uow:
            existing = await uow.users.get_by_email(email)
            if existing:
                raise ConflictError(detail='Email is already registered')

            try:
                return await uow.users.create(
                    email=email,
                    hashed_password=self._password_hasher.hash(password),
                )
            except RepositoryConflictError as exc:
                raise ConflictError(detail='Email is already registered') from exc

    async def login(self, email: str, password: str) -> TokenPairDTO:
        async with self._uow_factory(UoWMode.READ_ONLY) as uow:
            user = await uow.users.get_by_email(email)

        if user is None or not self._password_hasher.verify(
            password, user.hashed_password
        ):
            raise AuthError()

        access_token = self._token_provider.issue_access_token(subject=str(user.id))
        refresh = self._token_provider.issue_refresh_token(subject=str(user.id))
        await self._allowlist.allow(
            refresh.jti, user.id, _refresh_ttl_seconds(refresh.expires_at)
        )
        return TokenPairDTO(access_token=access_token, refresh_token=refresh.token)

    async def refresh(self, refresh_token: str) -> TokenPairDTO:
        decoded = self._token_provider.decode(refresh_token)
        if decoded is None:
            raise AuthError()
        if decoded.token_type != 'refresh':
            raise AuthError()

        jti = decoded.jti
        sub = decoded.subject
        if not jti or not sub:
            raise AuthError()

        allowed_user_id = await self._allowlist.get_user_id(jti)
        if allowed_user_id is None:
            raise AuthError()

        try:
            user_id = int(sub)
        except ValueError as exc:
            raise AuthError() from exc

        async with self._uow_factory(UoWMode.READ_ONLY) as uow:
            user = await uow.users.get_by_id(user_id)

        if not user or user.id != allowed_user_id:
            raise AuthError()

        await self._allowlist.revoke(jti)

        access_token = self._token_provider.issue_access_token(subject=str(user.id))
        new_refresh = self._token_provider.issue_refresh_token(subject=str(user.id))
        await self._allowlist.allow(
            new_refresh.jti, user.id, _refresh_ttl_seconds(new_refresh.expires_at)
        )
        return TokenPairDTO(access_token=access_token, refresh_token=new_refresh.token)

    async def logout(self, refresh_token: str) -> None:
        decoded = self._token_provider.decode(refresh_token)
        if decoded is None:
            return None
        if decoded.token_type != 'refresh':
            return None
        jti = decoded.jti
        if not jti:
            return None
        await self._allowlist.revoke(jti)
        return None
