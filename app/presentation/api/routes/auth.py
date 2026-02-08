from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from fastapi_limiter.depends import RateLimiter
from pydantic import EmailStr, TypeAdapter, ValidationError
from app.presentation.api.deps import get_auth_use_case
from app.presentation.schemas import (
    RefreshTokenRequest,
    TokenPair,
    UserCreate,
    UserRetrieve,
)
from app.application.errors import AuthError
from app.application.use_cases import AuthUseCase

router = APIRouter(tags=['Auth'])


@router.post(
    '/register/',
    response_model=UserRetrieve,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(RateLimiter(times=5, seconds=60))],
)
async def register(
    user_in: UserCreate,
    service: AuthUseCase = Depends(get_auth_use_case),
) -> UserRetrieve:
    user = await service.register(str(user_in.email), user_in.password)
    email = TypeAdapter(EmailStr).validate_python(user.email)
    return UserRetrieve(id=user.id, email=email, created_at=user.created_at)


@router.post(
    '/token/',
    response_model=TokenPair,
    dependencies=[Depends(RateLimiter(times=10, seconds=60))],
)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    service: AuthUseCase = Depends(get_auth_use_case),
) -> TokenPair:
    try:
        email = TypeAdapter(EmailStr).validate_python(form_data.username)
    except ValidationError:
        raise AuthError()
    token_pair = await service.login(str(email), form_data.password)
    return TokenPair(
        access_token=token_pair.access_token,
        refresh_token=token_pair.refresh_token,
        token_type=token_pair.token_type,
    )


@router.post(
    '/token/refresh/',
    response_model=TokenPair,
    dependencies=[Depends(RateLimiter(times=20, seconds=60))],
)
async def refresh_token(
    payload: RefreshTokenRequest,
    service: AuthUseCase = Depends(get_auth_use_case),
) -> TokenPair:
    token_pair = await service.refresh(payload.refresh_token)
    return TokenPair(
        access_token=token_pair.access_token,
        refresh_token=token_pair.refresh_token,
        token_type=token_pair.token_type,
    )


@router.post('/token/logout/', status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    payload: RefreshTokenRequest,
    service: AuthUseCase = Depends(get_auth_use_case),
) -> None:
    await service.logout(payload.refresh_token)
    return None
