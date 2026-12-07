import logging
import re
from collections.abc import Sequence
from email.message import EmailMessage

import aiosmtplib

from src.core.config import EmailConfig
from src.shared.application.ports.email_port import EmailPort

logger = logging.getLogger(__name__)

_TIMEOUT_SECONDS = 15.0


class SmtpEmailService(EmailPort):
    def __init__(self, config: EmailConfig) -> None:
        self._config = config

    @property
    def is_available(self) -> bool:
        return bool(self._config.host and self._config.sender)

    async def send(
        self,
        *,
        to: Sequence[str],
        subject: str,
        html: str,
        text: str | None = None,
        cc: Sequence[str] = (),
        bcc: Sequence[str] = (),
    ) -> bool:
        if not self.is_available:
            logger.info("Email not configured; skipping subject=%s", subject)
            return False

        message = EmailMessage()
        message["From"] = self._config.sender
        message["To"] = ", ".join(to)
        if cc:
            message["Cc"] = ", ".join(cc)
        message["Subject"] = subject
        message.set_content(text or _html_to_text(html))
        message.add_alternative(html, subtype="html")

        try:
            await aiosmtplib.send(
                message,
                hostname=self._config.host,
                port=self._config.port,
                username=self._config.user,
                password=self._config.password,
                start_tls=self._config.starttls,
                recipients=[*to, *cc, *bcc],
                timeout=_TIMEOUT_SECONDS,
            )
        except (aiosmtplib.SMTPException, OSError, ValueError) as error:
            # The error text may contain addresses: log its type only.
            logger.error("Email not sent: %s", type(error).__name__)
            return False
        return True


def _html_to_text(html: str) -> str:
    """Plain text fallback for clients that do not render HTML."""
    text = re.sub(r"<br\s*/?>", "\n", html, flags=re.IGNORECASE)
    text = re.sub(r"</p>", "\n\n", text, flags=re.IGNORECASE)
    return re.sub(r"<[^>]+>", "", text).strip()
