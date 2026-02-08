from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.domain.entities.order import OrderStatus


class DomainError(Exception):
    code = 'domain_error'

    def __init__(self, detail: str) -> None:
        self.detail = detail
        super().__init__(detail)


class InvalidStatusTransitionError(DomainError):
    code = 'invalid_status_transition'

    def __init__(self, current: 'OrderStatus', target: 'OrderStatus') -> None:
        super().__init__(
            f'Transition from {current.value} to {target.value} is not allowed'
        )
