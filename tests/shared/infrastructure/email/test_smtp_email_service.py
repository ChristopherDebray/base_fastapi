import logging
from unittest.mock import AsyncMock

import aiosmtplib
import pytest

from src.core.config import EmailConfig
from src.shared.infrastructure.email.smtp_email_service import SmtpEmailService

CONFIG = EmailConfig(host="smtp.test", port=587, sender="app@example.com")
RECIPIENT = "jane.doe@example.com"


@pytest.fixture
def smtp(monkeypatch: pytest.MonkeyPatch) -> AsyncMock:
    send = AsyncMock()
    monkeypatch.setattr(aiosmtplib, "send", send)
    return send


async def _send(config: EmailConfig = CONFIG) -> bool:
    return await SmtpEmailService(config).send(
        to=[RECIPIENT],
        bcc=["hidden@example.com"],
        subject="Hello",
        html="<p>Hi<br>there</p>",
    )


async def test_send_builds_a_text_and_html_message(smtp: AsyncMock) -> None:
    assert await _send() is True

    message = smtp.await_args.args[0]
    assert message["From"] == "app@example.com"
    assert message["To"] == RECIPIENT
    assert message["Bcc"] is None
    assert message.get_body(("plain",)).get_content().strip() == "Hi\nthere"
    assert smtp.await_args.kwargs["recipients"] == [RECIPIENT, "hidden@example.com"]
    assert smtp.await_args.kwargs["start_tls"] is True


@pytest.mark.parametrize(
    "config",
    [
        EmailConfig(host=None, port=587, sender="app@example.com"),
        EmailConfig(host="smtp.test", port=587, sender=None),
    ],
)
async def test_send_when_not_configured_returns_false(
    config: EmailConfig, smtp: AsyncMock
) -> None:
    assert await _send(config) is False
    smtp.assert_not_awaited()


async def test_send_failure_returns_false_without_logging_addresses(
    smtp: AsyncMock, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    smtp.side_effect = aiosmtplib.SMTPException(f"rejected {RECIPIENT}")

    assert await _send() is False
    assert "SMTPException" in caplog.text
    assert RECIPIENT not in caplog.text
