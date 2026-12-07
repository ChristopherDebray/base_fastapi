import pytest

from scripts.create_dev_token import ensure_local


@pytest.mark.parametrize("environment", ["staging", "production"])
def test_dev_token_is_refused_outside_local(environment: str) -> None:
    with pytest.raises(SystemExit):
        ensure_local(environment)


def test_dev_token_is_allowed_locally() -> None:
    ensure_local("local")
