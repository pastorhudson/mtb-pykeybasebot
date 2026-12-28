import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

import botcommands.natural_chat as natural_chat
import botcommands.tldr as tldr
import pykeybasebot.types.chat1 as chat1
from pykeybasebot.chat_client import ChatClient


class StubBot:
    async def ensure_initialized(self):
        return None


class StubChatClient(ChatClient):
    def __init__(self, result):
        super().__init__(StubBot())
        self.result = result

    async def execute(self, command):
        return self.result


def test_chat_get_preserves_message_list():
    expected_message = {"msg": {"id": 6, "content": {"text": {"body": "hi"}}}}
    client = StubChatClient({"messages": [expected_message]})

    response = asyncio.run(client.get("conversation-id", 6))

    assert response.message == [expected_message]
    assert isinstance(response.message, list)


def test_unfurl_decodes_numeric_type_and_lowercase_payload():
    result = chat1.UnfurlResult.from_dict({
        "unfurl": {
            "unfurlType": 0,
            "generic": {
                "title": "An article",
                "url": "https://example.com",
                "siteName": "example.com",
                "description": "A description",
            },
        },
        "url": "https://example.com",
    })

    assert isinstance(result.unfurl, chat1.Unfurl__GENERIC)
    assert result.unfurl.generic.title == "An article"


def test_emoji_remote_source_decodes_numeric_type_and_lowercase_payload():
    emoji = chat1.HarvestedEmoji.from_dict({
        "alias": "custom",
        "isBig": False,
        "isCrossTeam": False,
        "source": {
            "typ": 0,
            "message": {"convID": "conversation-id", "msgID": 6, "isAlias": False},
        },
    })

    assert isinstance(emoji.source, chat1.EmojiRemoteSource__MESSAGE)
    assert emoji.source.message.msg_id == 6


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ({"msg": {"content": {"text": {"body": "hello"}}}}, "hello"),
        ({"msg": {"content": {"attachment": {"object": {"title": "attached"}}}}}, "attached"),
        ({"msg": {"content": {"system": {}}}}, None),
    ],
)
def test_reaction_target_body_handles_text_attachment_and_non_text(message, expected):
    response = SimpleNamespace(message=[message])

    assert natural_chat.get_original_message_body(response) == expected


def test_reaction_target_body_handles_missing_target():
    assert natural_chat.get_original_message_body(SimpleNamespace(message=[])) is None


def test_tldr_url_parser_handles_missing_url():
    assert tldr.get_first_url("!tldr") is None


def test_marvn_reaction_uses_async_responses_web_search(monkeypatch):
    create = AsyncMock(return_value=SimpleNamespace(output_text="Marvn replies"))
    monkeypatch.setattr(natural_chat, "get_convo", lambda: "")
    monkeypatch.setattr(
        natural_chat,
        "AsyncOpenAI",
        lambda **kwargs: SimpleNamespace(responses=SimpleNamespace(create=create)),
    )

    result = asyncio.run(natural_chat.get_marvn_reaction("alice", "hello"))

    assert result == "Marvn replies"
    assert create.await_args.kwargs["model"] == "gpt-6.2-sol"
    assert create.await_args.kwargs["tools"] == [{"type": "web_search"}]


def test_tldr_uses_async_configurable_model(monkeypatch):
    create = AsyncMock(return_value=SimpleNamespace(output_text="A concise summary"))
    monkeypatch.setattr(
        tldr,
        "AsyncOpenAI",
        lambda **kwargs: SimpleNamespace(responses=SimpleNamespace(create=create)),
    )
    monkeypatch.setattr(tldr, "scrape_article_playwright", AsyncMock(return_value="Article text"))
    monkeypatch.setattr(tldr, "get_convo", lambda: "")
    monkeypatch.setenv("OPENAI_TLDR_MODEL", "test-summary-model")

    result = asyncio.run(tldr.get_gpt_summary("https://example.com/article"))

    assert "A concise summary" in result
    assert create.await_args.kwargs["model"] == "test-summary-model"


def test_tldr_returns_failure_signal_when_openai_fails(monkeypatch):
    create = AsyncMock(side_effect=RuntimeError("API unavailable"))
    monkeypatch.setattr(
        tldr,
        "AsyncOpenAI",
        lambda **kwargs: SimpleNamespace(responses=SimpleNamespace(create=create)),
    )
    monkeypatch.setattr(tldr, "scrape_article_playwright", AsyncMock(return_value="Article text"))
    monkeypatch.setattr(tldr, "get_convo", lambda: "")

    result = asyncio.run(tldr.get_gpt_summary("https://example.com/article"))

    assert result == "Error processing content."