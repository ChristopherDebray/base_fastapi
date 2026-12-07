from src.modules.users.domain.entities.user import User, UserRole


def make_user(**values: object) -> User:
    fields: dict = {
        "issuer": "https://idp.test",
        "subject": "subject-1",
        "email": "jane.doe@example.com",
        "display_name": "Jane Doe",
        "role": UserRole.MEMBER,
    }
    return User(**(fields | values))
