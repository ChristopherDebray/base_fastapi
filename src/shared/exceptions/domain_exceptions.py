"""Domain-level exceptions."""


class DomainException(Exception):
    """Base exception for all domain errors."""

    pass


class EntityNotFoundError(DomainException):
    """Raised when an entity is not found."""

    def __init__(self, entity_name: str, entity_id: str) -> None:
        self.entity_name = entity_name
        self.entity_id = entity_id
        super().__init__(f"{entity_name} with id {entity_id} not found")


class ValidationError(DomainException):
    """Raised when validation fails."""

    pass


class InvalidOperationError(DomainException):
    """Raised when an operation is invalid in the current state."""

    pass


class DuplicateEntityError(DomainException):
    """Raised when creating an entity that already exists."""

    def __init__(self, entity_name: str, value: str) -> None:
        self.entity_name = entity_name
        self.value = value
        super().__init__(f"{entity_name} '{value}' already exists")


class ExternalServiceError(DomainException):
    """Raised when a call to an external service fails."""

    def __init__(self, service_name: str) -> None:
        self.service_name = service_name
        super().__init__(f"{service_name} request failed")


class AuthenticationError(DomainException):
    """Raised when the caller cannot be identified."""


class PermissionDeniedError(DomainException):
    """Raised when the caller is known but not allowed."""


class ProviderNotConfiguredError(DomainException):
    """Raised when a feature needs an external provider that is not configured."""
