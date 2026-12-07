from src.core.config import get_settings
from src.shared.application.ports.email_port import EmailPort
from src.shared.infrastructure.email.smtp_email_service import SmtpEmailService


def get_email() -> EmailPort:
    return SmtpEmailService(get_settings().email)
