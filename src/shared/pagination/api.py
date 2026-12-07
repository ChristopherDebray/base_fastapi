"""Query parameters and response shape of paginated routes."""

from collections.abc import Sequence

from fastapi import Query
from pydantic import BaseModel

from src.shared.pagination.params import PaginationParams

_MAX_LIMIT = 100


def get_pagination(
    skip: int = Query(0, ge=0),
    limit: int = Query(PaginationParams.limit, ge=1, le=_MAX_LIMIT),
) -> PaginationParams:
    return PaginationParams(skip=skip, limit=limit)


class Page[Item](BaseModel):
    items: list[Item]
    total: int
    skip: int
    limit: int

    @classmethod
    def of(
        cls, items: Sequence[Item], total: int, pagination: PaginationParams
    ) -> "Page[Item]":
        return cls(
            items=list(items),
            total=total,
            skip=pagination.skip,
            limit=pagination.limit,
        )
