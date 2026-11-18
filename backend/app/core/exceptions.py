from __future__ import annotations


class LeadPilotException(Exception):
    status_code: int = 500
    detail: str = "Internal server error"

    def __init__(self, detail: str | None = None):
        self.detail = detail or self.__class__.detail
        super().__init__(self.detail)


class AuthenticationError(LeadPilotException):
    status_code = 401
    detail = "Authentication failed"


class AuthorizationError(LeadPilotException):
    status_code = 403
    detail = "Not authorized"


class NotFoundError(LeadPilotException):
    status_code = 404
    detail = "Resource not found"


class ConflictError(LeadPilotException):
    status_code = 409
    detail = "Resource already exists"


class ValidationError(LeadPilotException):
    status_code = 422
    detail = "Validation error"


class TenantIsolationError(LeadPilotException):
    status_code = 403
    detail = "Access to this resource is not allowed"
