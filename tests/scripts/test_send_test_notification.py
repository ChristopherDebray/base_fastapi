from unittest.mock import AsyncMock

import pytest

from scripts.send_test_notification import send
from src.shared.application.ports.channel_message_port import MessageChannel


async def _send(argv: list[str], sent: bool = True) -> tuple[int, AsyncMock, AsyncMock]:
    channels, direct, email = AsyncMock(), AsyncMock(), AsyncMock()
    channels.send.return_value = direct.send.return_value = sent
    email.send.return_value = sent
    return await send(argv, channels, direct, email), channels, direct


async def test_send_to_a_channel_uses_the_channel_port() -> None:
    code, channels, direct = await _send(["--channel", "project_team"])

    assert code == 0
    assert channels.send.await_args.args[0] == MessageChannel.PROJECT_TEAM
    direct.send.assert_not_awaited()


async def test_send_to_an_email_uses_the_direct_port() -> None:
    code, channels, direct = await _send(["--email", "jane.doe@example.com"])

    assert code == 0
    assert direct.send.await_args.args[0] == "jane.doe@example.com"
    channels.send.assert_not_awaited()


async def test_send_that_fails_exits_with_an_error_code() -> None:
    code, _, _ = await _send(["--channel", "project_team"], sent=False)

    assert code == 1


async def test_send_without_destination_is_rejected() -> None:
    with pytest.raises(SystemExit):
        await _send([])


async def test_send_by_smtp_uses_the_email_port() -> None:
    channels, direct, email = AsyncMock(), AsyncMock(), AsyncMock()
    email.send.return_value = True

    code = await send(["--smtp", "jane.doe@example.com"], channels, direct, email)

    assert code == 0
    assert email.send.await_args.kwargs["to"] == ["jane.doe@example.com"]
    direct.send.assert_not_awaited()
