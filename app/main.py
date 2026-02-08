from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi_limiter import FastAPILimiter
from redis.asyncio import Redis

from app.presentation.api.routes import auth_router as auth, orders_router as orders
from app.infrastructure import settings
from app.application.errors import ServiceError
from app.domain.errors import DomainError, InvalidStatusTransitionError


@asynccontextmanager
async def lifespan(fastapi_app: FastAPI):
    redis = Redis.from_url(settings.redis_url, decode_responses=True)
    fastapi_app.state.redis = redis
    await FastAPILimiter.init(redis)
    yield
    await redis.close()


app = FastAPI(title='Orders API', lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allow_origins_list,
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

app.include_router(auth)
app.include_router(orders)


@app.exception_handler(ServiceError)
async def service_error_handler(_: Request, exc: ServiceError):
    return JSONResponse(
        status_code=exc.status_code,
        content={'detail': exc.detail, 'code': exc.code},
    )


@app.exception_handler(DomainError)
async def domain_error_handler(_: Request, exc: DomainError):
    status_code = 409 if isinstance(exc, InvalidStatusTransitionError) else 400
    return JSONResponse(
        status_code=status_code,
        content={'detail': exc.detail, 'code': exc.code},
    )
