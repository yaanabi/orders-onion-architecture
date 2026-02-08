class ServiceError(Exception):
    status_code = 400
    code = 'service_error'
    detail = 'Service error'

    def __init__(self, detail: str | None = None) -> None:
        self.detail = detail or self.detail
        super().__init__(self.detail)


class AccessDeniedError(ServiceError):
    status_code = 403
    code = 'access_denied'
    detail = 'Access denied'


class NotFoundError(ServiceError):
    status_code = 404
    code = 'not_found'
    detail = 'Not found'


class ConflictError(ServiceError):
    status_code = 409
    code = 'conflict'
    detail = 'Conflict'


class AuthError(ServiceError):
    status_code = 401
    code = 'invalid_credentials'
    detail = 'Invalid credentials'


class RepositoryConflictError(Exception):
    """Infrastructure storage conflict mapped to application layer."""
