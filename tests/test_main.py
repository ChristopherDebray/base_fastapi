import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.exc import IntegrityError

from src.main import create_app
from src.shared.exceptions.domain_exceptions import (
    DomainException,
    DuplicateEntityError,
    EntityNotFoundError,
    ExternalServiceError,
    InvalidOperationError,
    ValidationError,
)


@pytest.mark.parametrize(
    ("error", "status_code"),
    [
        (EntityNotFoundError("Item", "1"), 404),
        (DuplicateEntityError("Item", "name"), 409),
        (InvalidOperationError("closed"), 409),
        (ValidationError("empty"), 422),
        (ExternalServiceError("Teams"), 502),
        (DomainException("other"), 400),
    ],
)
async def test_domain_error_is_turned_into_its_http_status(
    error: DomainException, status_code: int
) -> None:
    app = create_app()

    @app.get("/boom")
    async def boom() -> None:
        raise error

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get("/boom")

    assert response.status_code == status_code
    assert response.json() == {"detail": str(error)}


@pytest.mark.parametrize(
    ("error", "status_code", "detail"),
    [
        (
            IntegrityError("INSERT", {}, Exception("key (email)=(a@b.c)")),
            409,
            "Conflict with existing data",
        ),
        (RuntimeError("password=hunter2"), 500, "Internal server error"),
    ],
)
async def test_technical_error_never_leaks_its_message(
    error: Exception, status_code: int, detail: str
) -> None:
    app = create_app()

    @app.get("/boom")
    async def boom() -> None:
        raise error

    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/boom")

    assert (response.status_code, response.json()) == (status_code, {"detail": detail})
