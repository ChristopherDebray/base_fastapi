"""Tests for the Adaptive Card rendering of a notification message."""

from src.shared.application.ports.notification_message import (
    CollapsibleSection,
    Fact,
    MessageAction,
    MessageTone,
    NotificationMessage,
)
from src.shared.infrastructure.notifications.adaptive_card import build_adaptive_card


def _text_of(block: dict) -> str:
    return block["inlines"][0]["text"]


class TestBuildAdaptiveCard:
    def test_card_is_a_teams_compatible_adaptive_card(self) -> None:
        card = build_adaptive_card("app", NotificationMessage(subject="Test"))

        assert card["type"] == "AdaptiveCard"
        assert card["version"] == "1.4"

    def test_header_shows_project_name_then_subject(self) -> None:
        card = build_adaptive_card(
            "app", NotificationMessage(subject="Incident assigné")
        )

        header = card["body"][0]
        assert _text_of(header) == "app > Incident assigné"
        assert header["inlines"][0]["weight"] == "Bolder"

    def test_lines_follow_the_header_in_order(self) -> None:
        message = NotificationMessage(
            subject="Test", lines=("Item ABC123", "Site Nord")
        )

        card = build_adaptive_card("app", message)

        assert [_text_of(block) for block in card["body"][1:]] == [
            "Item ABC123",
            "Site Nord",
        ]

    def test_only_the_first_line_is_separated_from_the_header(self) -> None:
        message = NotificationMessage(subject="Test", lines=("une", "deux"))

        card = build_adaptive_card("app", message)

        assert card["body"][1]["separator"] is True
        assert "separator" not in card["body"][2]

    def test_dynamic_text_is_rendered_as_plain_text_runs(self) -> None:
        injected = "[cliquez ici](https://evil.example.com)"

        card = build_adaptive_card(
            "app", NotificationMessage(subject="Test", lines=(injected,))
        )

        block = card["body"][1]
        assert block["type"] == "RichTextBlock"
        assert block["inlines"][0] == {"type": "TextRun", "text": injected}

    def test_empty_lines_are_ignored(self) -> None:
        message = NotificationMessage(subject="Test", lines=("", "contenu"))

        card = build_adaptive_card("app", message)

        assert [_text_of(block) for block in card["body"][1:]] == ["contenu"]

    def test_actions_become_open_url_buttons(self) -> None:
        message = NotificationMessage(
            subject="Test",
            actions=(MessageAction(label="Ouvrir", url="https://app.example.com/1"),),
        )

        card = build_adaptive_card("app", message)

        assert card["actions"] == [
            {
                "type": "Action.OpenUrl",
                "title": "Ouvrir",
                "url": "https://app.example.com/1",
            }
        ]

    def test_card_without_action_has_no_actions_key(self) -> None:
        card = build_adaptive_card("app", NotificationMessage(subject="Test"))

        assert "actions" not in card


def test_build_with_an_icon_puts_it_before_the_project_name() -> None:
    card = build_adaptive_card("app", NotificationMessage("Sujet", icon="✅"))

    assert card["body"][0]["inlines"][0]["text"] == "✅ app > Sujet"


def test_build_with_a_collapsible_section_hides_its_facts_until_clicked() -> None:
    section = CollapsibleSection("P1", (Fact("Client", "[lien](http://x)"),))

    card = build_adaptive_card(
        "app",
        NotificationMessage("Sujet", (section,), tone=MessageTone.SUCCESS),
    )

    block = card["body"][1]
    facts = block["items"][1]
    assert block["selectAction"]["targetElements"] == [facts["id"]]
    assert facts["isVisible"] is False
    assert card["body"][0]["style"] == "good"
    value = facts["items"][0]["columns"][1]["items"][0]
    assert value["type"] == "RichTextBlock"
