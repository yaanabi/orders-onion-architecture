from datetime import datetime, timedelta, UTC
import uuid
from argon2 import PasswordHasher as Argon2Hasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from jose import JWTError, jwt

from app.application.dto import DecodedTokenDTO, RefreshTokenIssueDTO
from app.infrastructure.config import settings


class Argon2PasswordHasher:
    def __init__(self) -> None:
        self._hasher = Argon2Hasher()

    def verify(self, plain_password: str, hashed_password: str) -> bool:
        try:
            return self._hasher.verify(hashed_password, plain_password)
        except (VerifyMismatchError, VerificationError, InvalidHashError):
            return False

    def hash(self, password: str) -> str:
        return self._hasher.hash(password)


class JoseTokenProvider:
    def __init__(
        self,
        secret_key: str,
        algorithm: str,
        access_token_expire_minutes: int,
        refresh_token_expire_days: int,
    ) -> None:
        self._secret_key = secret_key
        self._algorithm = algorithm
        self._access_token_expire_minutes = access_token_expire_minutes
        self._refresh_token_expire_days = refresh_token_expire_days

    @classmethod
    def from_settings(cls) -> 'JoseTokenProvider':
        return cls(
            secret_key=settings.jwt_secret_key,
            algorithm=settings.jwt_algorithm,
            access_token_expire_minutes=settings.access_token_expire_minutes,
            refresh_token_expire_days=settings.refresh_token_expire_days,
        )

    def issue_access_token(
        self, subject: str, expires_delta: timedelta | None = None
    ) -> str:
        if expires_delta is None:
            expires_delta = timedelta(minutes=self._access_token_expire_minutes)
        expire = datetime.now(UTC) + expires_delta
        to_encode = {'sub': subject, 'exp': expire, 'type': 'access'}
        return jwt.encode(to_encode, self._secret_key, algorithm=self._algorithm)

    def issue_refresh_token(self, subject: str) -> RefreshTokenIssueDTO:
        jti = uuid.uuid4().hex
        expire = datetime.now(UTC) + timedelta(days=self._refresh_token_expire_days)
        to_encode = {'sub': subject, 'exp': expire, 'jti': jti, 'type': 'refresh'}
        token = jwt.encode(to_encode, self._secret_key, algorithm=self._algorithm)
        return RefreshTokenIssueDTO(token=token, jti=jti, expires_at=expire)

    def decode(self, token: str) -> DecodedTokenDTO | None:
        try:
            decoded = jwt.decode(token, self._secret_key, algorithms=[self._algorithm])
        except JWTError:
            return None
        return DecodedTokenDTO(
            subject=decoded.get('sub'),
            token_type=decoded.get('type'),
            jti=decoded.get('jti'),
        )
