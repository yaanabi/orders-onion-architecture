from dataclasses import dataclass
from datetime import datetime


@dataclass(slots=True)
class TokenPairDTO:
    access_token: str
    refresh_token: str
    token_type: str = 'bearer'


@dataclass(slots=True)
class DecodedTokenDTO:
    subject: str | None
    token_type: str | None
    jti: str | None


@dataclass(slots=True)
class RefreshTokenIssueDTO:
    token: str
    jti: str
    expires_at: datetime
