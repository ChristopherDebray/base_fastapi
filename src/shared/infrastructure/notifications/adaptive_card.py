"""Adaptive Card rendering of a notification message.

Texts are rendered as ``TextRun`` elements, which Teams displays literally:
a value coming from outside cannot inject Markdown links into the card.
"""

from typing import Any

from src.shared.application.ports.notification_message import (
    CollapsibleSection,
    Fact,
    GroupTitle,
    MessageBlock,
    MessageTone,
    NotificationMessage,
    TextSegment,
)

_SCHEMA = "http://adaptivecards.io/schemas/adaptive-card.json"
_VERSION = "1.4"
_BANNER_STYLES = {MessageTone.SUCCESS: "good", MessageTone.DANGER: "attention"}
_FACT_LABEL_WIDTH = "160px"


def build_adaptive_card(
    project_name: str, message: NotificationMessage
) -> dict[str, Any]:
    """Build the card: header, lines and sections, then link buttons."""
    body = [_header(project_name, message)]
    lines = [line for line in message.lines if line]
    for index, line in enumerate(lines):
        blocks = _blocks(f"section-{index}", line)
        if index == 0:
            blocks[0]["separator"] = message.tone is None
        elif not isinstance(line, GroupTitle | CollapsibleSection):
            blocks[0].setdefault("spacing", "Small")
        body.extend(blocks)

    card: dict[str, Any] = {
        "type": "AdaptiveCard",
        "$schema": _SCHEMA,
        "version": _VERSION,
        "body": body,
    }
    if message.tone:
        card["msteams"] = {"width": "Full"}
    if message.actions:
        card["actions"] = [
            {"type": "Action.OpenUrl", "title": action.label, "url": action.url}
            for action in message.actions
        ]
    return card


def _header(project_name: str, message: NotificationMessage) -> dict[str, Any]:
    """ "<project> > <subject>", or a banner when the message has a tone."""
    icon = f"{message.icon} " if message.icon else ""
    if message.tone is None:
        title = f"{icon}{project_name} > {message.subject}"
        return _text_block(title, weight="Bolder", size="Medium")
    subtitle = " · ".join(filter(None, (project_name, message.subtitle)))
    return {
        "type": "Container",
        "style": _BANNER_STYLES[message.tone],
        "bleed": True,
        "items": [
            _text_block(f"{icon}{message.subject}", weight="Bolder", size="Large"),
            _text_block(subtitle, isSubtle=True) | {"spacing": "None"},
        ],
    }


def _blocks(block_id: str, line: MessageBlock) -> list[dict[str, Any]]:
    match line:
        case CollapsibleSection():
            return [_section(block_id, line)]
        case GroupTitle(segments=segments):
            return [_line_block(segments) | {"separator": True, "spacing": "Medium"}]
        case str():
            return [_text_block(line)]
        case _:
            return [_line_block(line)]


def _section(facts_id: str, section: CollapsibleSection) -> dict[str, Any]:
    """A shaded block: a clickable title row, then facts hidden until clicked."""
    title_row = _text_block(f"▸ {section.title}", weight="Bolder")
    toggle = {"type": "Action.ToggleVisibility", "targetElements": [facts_id]}
    facts = {
        "type": "Container",
        "id": facts_id,
        "isVisible": False,
        "items": [_fact_row(fact) for fact in section.facts],
    }
    return {
        "type": "Container",
        "style": "emphasis",
        "spacing": "Small",
        "selectAction": toggle,
        "items": [title_row, facts],
    }


def _fact_row(fact: Fact) -> dict[str, Any]:
    # Not a FactSet: Teams reads Markdown there, and values come from outside.
    return {
        "type": "ColumnSet",
        "spacing": "Small",
        "columns": [
            _column(_FACT_LABEL_WIDTH, _text_block(fact.label, weight="Bolder")),
            _column("stretch", _text_block(fact.value)),
        ],
    }


def _column(width: str, item: dict[str, Any]) -> dict[str, Any]:
    return {"type": "Column", "width": width, "items": [item]}


def _line_block(segments: tuple[TextSegment, ...]) -> dict[str, Any]:
    return {
        "type": "RichTextBlock",
        "inlines": [
            {"type": "TextRun", "text": segment.text}
            | ({"weight": "Bolder"} if segment.bold else {})
            for segment in segments
        ],
    }


def _text_block(text: str, **style: Any) -> dict[str, Any]:
    return {
        "type": "RichTextBlock",
        "inlines": [{"type": "TextRun", "text": text, **style}],
    }
