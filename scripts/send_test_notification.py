"""Send a test notification to check the Teams flows or the SMTP server.

python -m scripts.send_test_notification --channel project_team
python -m scripts.send_test_notification --email jane.doe@example.com   (Teams)
python -m scripts.send_test_notification --smtp jane.doe@example.com    (mail)
"""

import argparse
import asyncio
import sys

from src.core.config import get_settings
from src.core.logging import configure_logging
from src.shared.application.ports.channel_message_port import (
    ChannelMessagePort,
    MessageChannel,
)
from src.shared.application.ports.direct_message_port import DirectMessagePort
from src.shared.application.ports.email_port import EmailPort
from src.shared.application.ports.notification_message import NotificationMessage
from src.shared.infrastructure.email.dependencies import get_email
from src.shared.infrastructure.notifications.dependencies import (
    get_channel_messages,
    get_direct_messages,
)

_MESSAGE = NotificationMessage(
    subject="Test de notification",
    lines=("Si vous lisez ceci, le flow fonctionne.",),
    icon="✅",
)


async def send(
    argv: list[str],
    channels: ChannelMessagePort,
    direct: DirectMessagePort,
    email: EmailPort,
) -> int:
    """Return the exit code: 0 once the message is accepted."""
    parser = argparse.ArgumentParser(description=__doc__)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--channel", type=MessageChannel, choices=list(MessageChannel))
    target.add_argument("--email")
    target.add_argument("--smtp")
    arguments = parser.parse_args(argv)

    if arguments.channel:
        sent = await channels.send(arguments.channel, _MESSAGE)
    elif arguments.email:
        sent = await direct.send(arguments.email, _MESSAGE)
    else:
        sent = await email.send(
            to=[arguments.smtp],
            subject=_MESSAGE.subject,
            html="<p>Si vous lisez ceci, l'envoi fonctionne.</p>",
        )
    return 0 if sent else 1


def main() -> None:
    configure_logging(get_settings().DEBUG)
    command = send(
        sys.argv[1:], get_channel_messages(), get_direct_messages(), get_email()
    )
    sys.exit(asyncio.run(command))


if __name__ == "__main__":
    main()
