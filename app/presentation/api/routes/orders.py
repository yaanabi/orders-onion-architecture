import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi_limiter.depends import RateLimiter
from app.presentation.api.deps import get_current_user, get_orders_use_case
from app.domain.entities import User
from app.application.use_cases import OrdersUseCase
from app.presentation.schemas import OrderCreate, OrderRetrieve, OrderUpdate

router = APIRouter(tags=['Orders'])


@router.post(
    '/orders/',
    response_model=OrderRetrieve,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(RateLimiter(times=10, seconds=60))],
)
async def create_order(
    order_in: OrderCreate,
    current_user: User = Depends(get_current_user),
    service: OrdersUseCase = Depends(get_orders_use_case),
) -> OrderRetrieve:
    order = await service.create(current_user.id, order_in.items, order_in.total_price)
    return OrderRetrieve.model_validate(order)


@router.get(
    '/orders/{order_id}/',
    response_model=OrderRetrieve,
    dependencies=[Depends(RateLimiter(times=30, seconds=60))],
)
async def get_order(
    order_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    service: OrdersUseCase = Depends(get_orders_use_case),
) -> OrderRetrieve:
    return OrderRetrieve.model_validate(await service.get(order_id, current_user.id))


@router.patch(
    '/orders/{order_id}/',
    response_model=OrderRetrieve,
    dependencies=[Depends(RateLimiter(times=10, seconds=60))],
)
async def update_order(
    order_id: uuid.UUID,
    order_in: OrderUpdate,
    current_user: User = Depends(get_current_user),
    service: OrdersUseCase = Depends(get_orders_use_case),
) -> OrderRetrieve:
    order = await service.update_status(order_id, current_user.id, order_in.status)
    return OrderRetrieve.model_validate(order)


@router.get(
    '/orders/user/{user_id}/',
    response_model=list[OrderRetrieve],
    dependencies=[Depends(RateLimiter(times=20, seconds=60))],
)
async def get_user_orders(
    user_id: int,
    current_user: User = Depends(get_current_user),
    service: OrdersUseCase = Depends(get_orders_use_case),
) -> list[OrderRetrieve]:
    if user_id != current_user.id:
        raise HTTPException(status_code=403, detail='Access denied')

    return [
        OrderRetrieve.model_validate(order)
        for order in await service.list_user_orders(user_id)
    ]
