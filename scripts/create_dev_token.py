"""Work locally without an identity provider.

python -m scripts.create_dev_token --email jane.doe@example.com --role ADMIN

Prints an access token to send as ``Authorization: Bearer <token>``.
"""

import argparse
import asyncio
import sys

from src.core.config import get_settings
from src.core.database import SessionLocal
from src.modules.auth.infrastructure.jwt_token_service import JwtTokenService
from src.modules.users.domain.entities.user import User, UserRole
from src.modules.users.infrastructure.database.repositories.user_repository_impl import (  # noqa: E501
    UserRepositoryImpl,
)

_ISSUER = "dev"


def ensure_local(environment: str) -> None:
    if environment != "local":
        sys.exit("Development tokens are only available with ENVIRONMENT=local")


async def create_token(email: str, role: UserRole) -> str:
    async with SessionLocal() as session:
        users = UserRepositoryImpl(session)
        user = await users.get_by_identity(_ISSUER, email)
        if user is None:
            user = User(issuer=_ISSUER, subject=email, email=email, display_name=email)
            await users.add(user)
        user.role = role
        await users.save(user)
        await session.commit()
    tokens = JwtTokenService(get_settings().SECRET_KEY)
    return tokens.issue_pair(user.id, user.token_version).access


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--email", required=True)
    parser.add_argument(
        "--role", type=UserRole, choices=list(UserRole), default=UserRole.ADMIN
    )
    arguments = parser.parse_args()
    ensure_local(get_settings().ENVIRONMENT)
    print(asyncio.run(create_token(arguments.email, arguments.role)))


if __name__ == "__main__":
    main()
