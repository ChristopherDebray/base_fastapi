import pytest
from fastapi import Depends, FastAPI
from httpx import ASGITransport, AsyncClient

from src.shared.pagination.api import Page, get_pagination
from src.shared.pagination.params import PaginationParams


def _app() -> FastAPI:
    app = FastAPI()

    @app.get("/items")
    async def items(
        pagination: PaginationParams = Depends(get_pagination),
    ) -> Page[int]:
        numbers = list(range(50))
        page = numbers[pagination.skip : pagination.skip + pagination.limit]
        return Page.of(page, len(numbers), pagination)

    return app


async def _get(query: str) -> tuple[int, dict]:
    transport = ASGITransport(app=_app())
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(f"/items{query}")
    return response.status_code, response.json()


async def test_page_returns_the_requested_slice_and_the_total() -> None:
    assert await _get("?skip=2&limit=3") == (
        200,
        {"items": [2, 3, 4], "total": 50, "skip": 2, "limit": 3},
    )


async def test_page_without_parameters_uses_the_default_size() -> None:
    _, body = await _get("")

    assert len(body["items"]) == 20


@pytest.mark.parametrize("query", ["?limit=101", "?limit=0", "?skip=-1"])
async def test_page_out_of_bounds_is_rejected(query: str) -> None:
    status_code, _ = await _get(query)

    assert status_code == 422
