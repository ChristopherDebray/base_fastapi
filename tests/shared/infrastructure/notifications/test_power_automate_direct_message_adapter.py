"""Tests for the Power Automate direct message adapter."""

import json
import logging

import httpx
import pytest

from src.core.config import NotificationConfig
from src.shared.application.ports.notification_message import NotificationMessage
from src.shared.infrastructure.notifications.adaptive_card import build_adaptive_card
from src.shared.infrastructure.notifications.power_automate_direct_message_adapter import (  # noqa: E501
    PowerAutomateDirectMessageAdapter,
)

WEBHOOK_URL = "https://flow.example.com/trigger?api-version=1&sig=TOPSIGNATURE"
SECRET = "TOPSECRET"
RECIPIENT = "jane.doe@example.com"
MESSAGE = NotificationMessage(subject="Test", lines=("contenu",))


def _config(
    url: str | None = WEBHOOK_URL, secret: str | None = SECRET
) -> NotificationConfig:
    return NotificationConfig(
        project_name="app",
        direct_webhook_url=url,
        webhook_secret=secret,
    )


class RecordingFlow:
    """Fake HTTP transport standing in for the Power Automate flow."""

    def __init__(self, status_code: int = 202, error: Exception | None = None):
        self.requests: list[httpx.Request] = []
        self._status_code = status_code
        self._error = error
        self.transport = httpx.MockTransport(self._handle)

    def _handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self._error:
            raise self._error
        return httpx.Response(self._status_code)


def _adapter(
    flow: RecordingFlow, config: NotificationConfig | None = None
) -> PowerAutomateDirectMessageAdapter:
    return PowerAutomateDirectMessageAdapter(
        config=config or _config(), transport=flow.transport
    )


class TestPowerAutomateDirectMessageAdapter:
    @pytest.mark.asyncio
    async def test_send_posts_secret_recipient_and_card_to_the_flow(self) -> None:
        flow = RecordingFlow()

        sent = await _adapter(flow).send(RECIPIENT, MESSAGE)

        assert sent is True
        [request] = flow.requests
        assert request.method == "POST"
        assert str(request.url) == WEBHOOK_URL
        assert json.loads(request.content) == {
            "secret": SECRET,
            "recipient": RECIPIENT,
            "card": build_adaptive_card("app", MESSAGE),
        }

    @pytest.mark.asyncio
    @pytest.mark.parametrize(("url", "secret"), [(None, SECRET), (WEBHOOK_URL, None)])
    async def test_send_when_not_configured_calls_nothing_and_returns_false(
        self, url: str | None, secret: str | None
    ) -> None:
        flow = RecordingFlow()
        adapter = _adapter(flow, _config(url=url, secret=secret))

        sent = await adapter.send(RECIPIENT, MESSAGE)

        assert adapter.is_available is False
        assert sent is False
        assert flow.requests == []

    @pytest.mark.asyncio
    async def test_send_when_flow_rejects_the_request_returns_false(self) -> None:
        sent = await _adapter(RecordingFlow(status_code=401)).send(RECIPIENT, MESSAGE)

        assert sent is False

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "flow",
        [
            RecordingFlow(status_code=401),
            RecordingFlow(error=httpx.ConnectError("unreachable")),
        ],
        ids=["rejected", "network_error"],
    )
    async def test_send_failure_log_names_the_flow(
        self, flow: RecordingFlow, caplog: pytest.LogCaptureFixture
    ) -> None:
        await _adapter(flow).send(RECIPIENT, MESSAGE)

        assert "direct message" in caplog.text

    @pytest.mark.asyncio
    async def test_send_on_network_error_returns_false_without_raising(self) -> None:
        flow = RecordingFlow(error=httpx.ConnectError(f"cannot reach {WEBHOOK_URL}"))

        sent = await _adapter(flow).send(RECIPIENT, MESSAGE)

        assert sent is False

    @pytest.mark.asyncio
    async def test_send_with_an_invalid_url_returns_false_without_raising(
        self,
    ) -> None:
        flow = RecordingFlow(error=httpx.InvalidURL("invalid"))

        assert await _adapter(flow).send(RECIPIENT, MESSAGE) is False

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "flow",
        [
            RecordingFlow(),
            RecordingFlow(status_code=500),
            RecordingFlow(error=httpx.ConnectError(f"cannot reach {WEBHOOK_URL}")),
        ],
        ids=["success", "rejected", "network_error"],
    )
    async def test_send_never_logs_the_url_signature_nor_the_secret(
        self, flow: RecordingFlow, caplog: pytest.LogCaptureFixture
    ) -> None:
        caplog.set_level(logging.DEBUG)

        await _adapter(flow).send(RECIPIENT, MESSAGE)

        assert "TOPSIGNATURE" not in caplog.text
        assert SECRET not in caplog.text

    @pytest.mark.asyncio
    async def test_send_keeps_the_request_log_with_a_masked_signature(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        caplog.set_level(logging.INFO)

        await _adapter(RecordingFlow()).send(RECIPIENT, MESSAGE)

        assert "sig=***" in caplog.text
