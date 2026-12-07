from dataclasses import dataclass


@dataclass(frozen=True)
class PaginationParams:
    skip: int = 0
    limit: int = 20
