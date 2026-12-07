"""Channel-agnostic content of a notification."""

from dataclasses import dataclass
from enum import StrEnum


@dataclass(frozen=True)
class MessageAction:
    """A link offered under the message."""

    label: str
    url: str


@dataclass(frozen=True)
class TextSegment:
    """A part of a line, possibly emphasised."""

    text: str
    bold: bool = False


MessageLine = str | tuple[TextSegment, ...]


class MessageTone(StrEnum):
    """Whether something is good news or needs attention."""

    SUCCESS = "success"
    DANGER = "danger"


@dataclass(frozen=True)
class GroupTitle:
    """A line opening a group of sections."""

    segments: tuple[TextSegment, ...]


@dataclass(frozen=True)
class Fact:
    """A labelled value."""

    label: str
    value: str


@dataclass(frozen=True)
class CollapsibleSection:
    """A titled block whose facts are shown on demand."""

    title: str
    facts: tuple[Fact, ...]


MessageBlock = MessageLine | GroupTitle | CollapsibleSection


@dataclass(frozen=True)
class NotificationMessage:
    """What a notification says, independently of where it is sent."""

    subject: str
    lines: tuple[MessageBlock, ...] = ()
    actions: tuple[MessageAction, ...] = ()
    icon: str | None = None
    tone: MessageTone | None = None
    """With a tone, the header is a coloured banner."""
    subtitle: str | None = None
