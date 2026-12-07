"""Teams identifiers of the shared destinations the application can post to.

These identifiers are not credentials, but they differ per project: they come from
the environment. A destination missing from the mapping is disabled. To get the identifiers from Teams, use "copy link" on:

- a group chat: ``.../l/chat/<chat_id>/...``
- a channel: ``.../l/channel/<channel_id>/...?groupId=<team_id>``
"""

from collections.abc import Mapping
from dataclasses import dataclass

from src.core.config import NotificationConfig
from src.shared.application.ports.channel_message_port import MessageChannel


@dataclass(frozen=True)
class TeamsGroupChat:
    """A group conversation, identified by its chat alone."""

    chat_id: str


@dataclass(frozen=True)
class TeamsChannel:
    """A channel, which only exists inside a team."""

    team_id: str
    channel_id: str


TeamsDestination = TeamsGroupChat | TeamsChannel


def teams_destinations(
    config: NotificationConfig,
) -> Mapping[MessageChannel, TeamsDestination]:
    """Destinations whose identifiers are configured.

    A channel inside a team is declared with ``TeamsChannel(team_id, channel_id)``.
    """
    destinations: dict[MessageChannel, TeamsDestination] = {}
    if config.project_team_chat_id:
        destinations[MessageChannel.PROJECT_TEAM] = TeamsGroupChat(
            chat_id=config.project_team_chat_id
        )
    return destinations
