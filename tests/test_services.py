from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
import json
import pytest
from app.schema import Conversation, Message, Platform
from app.metrics import ConversationMetrics, ParticipantMetrics
from app.services import tone, patterns


def _msg(id, sender, ts, content="hi"):
    return Message(id=id, platform=Platform.WHATSAPP, sender=sender, timestamp=ts, content=content)


BASE = datetime(2024, 4, 4, 10, 0, 0)


def _conv(participants=None):
    msgs = [
        _msg(0, "Ana", BASE, "hello"),
        _msg(1, "Bob", BASE + timedelta(minutes=5), "hi"),
    ]
    return Conversation(
        platform=Platform.WHATSAPP,
        participants=participants or ["Ana", "Bob"],
        messages=msgs,
    )


def _metrics():
    return ConversationMetrics(
        participants={
            "Ana": ParticipantMetrics(name="Ana", message_count=2, initiations=2),
            "Bob": ParticipantMetrics(name="Bob", message_count=3, initiations=1),
        },
        total_messages=5,
        logistics_drift_points=[],
        imbalance_ratio=1.5,
    )


_TONE_RESPONSE = {
    "overall_tone": "warm",
    "emotional_polarity": "positive",
    "engagement_balance": "balanced",
    "red_flags": [],
    "green_flags": ["friendly"],
    "pattern_summary": "Fine.",
    "per_participant": {
        "Ana": {"tone": "warm", "investment_level": "high", "notable_behaviors": []},
        "Bob": {"tone": "warm", "investment_level": "medium", "notable_behaviors": []},
    },
}

_PATTERNS_RESPONSE = {
    "recurring_patterns": ["initiates often"],
    "blind_spots": ["over-explains"],
    "what_works": ["warm tone"],
    "overall_summary": "Good communicator overall.",
}


def _make_claude_response(payload: dict):
    block = MagicMock()
    block.type = "text"
    block.text = json.dumps(payload)
    response = MagicMock()
    response.content = [block]
    return response


# ── tone.analyze ──────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_tone_analyze_no_context():
    with patch.object(tone._client.messages, "create", new=AsyncMock(
        return_value=_make_claude_response(_TONE_RESPONSE)
    )):
        result = await tone.analyze(_conv())
    assert result["overall_tone"] == "warm"


@pytest.mark.asyncio
async def test_tone_analyze_with_context():
    with patch.object(tone._client.messages, "create", new=AsyncMock(
        return_value=_make_claude_response(_TONE_RESPONSE)
    )) as mock_create:
        await tone.analyze(_conv(), context="They met at a party")
    call_args = mock_create.call_args
    user_msg = call_args.kwargs["messages"][0]["content"]
    assert "They met at a party" in user_msg


@pytest.mark.asyncio
async def test_tone_analyze_skips_media_and_deleted():
    msgs = [
        _msg(0, "Ana", BASE, "hello"),
        Message(id=1, platform=Platform.WHATSAPP, sender="Bob",
                timestamp=BASE + timedelta(minutes=1), content="", is_media=True),
        Message(id=2, platform=Platform.WHATSAPP, sender="Bob",
                timestamp=BASE + timedelta(minutes=2), content="", is_deleted=True),
    ]
    conv = Conversation(platform=Platform.WHATSAPP, participants=["Ana", "Bob"], messages=msgs)
    with patch.object(tone._client.messages, "create", new=AsyncMock(
        return_value=_make_claude_response(_TONE_RESPONSE)
    )) as mock_create:
        await tone.analyze(conv)
    user_msg = mock_create.call_args.kwargs["messages"][0]["content"]
    assert "Ana: hello" in user_msg
    assert "Bob" not in user_msg


@pytest.mark.asyncio
async def test_tone_analyze_no_text_block_returns_empty():
    block = MagicMock()
    block.type = "thinking"
    response = MagicMock()
    response.content = [block]
    with patch.object(tone._client.messages, "create", new=AsyncMock(return_value=response)):
        result = await tone.analyze(_conv())
    assert result == {}


# ── patterns._resolve_user ────────────────────────────────────────────────────

def test_resolve_user_by_name():
    conv = _conv()
    result = _metrics()
    resolved = patterns._resolve_user(conv, result, "ana")
    assert resolved == "Ana"


def test_resolve_user_fallback_by_initiations():
    conv = _conv()
    result = _metrics()
    # Ana has 2 initiations, Bob has 1 → fallback picks fewer initiations = Bob
    resolved = patterns._resolve_user(conv, result, None)
    assert resolved == "Bob"


def test_resolve_user_fallback_by_count_when_initiations_tie():
    conv = _conv()
    result = ConversationMetrics(
        participants={
            "Ana": ParticipantMetrics(name="Ana", message_count=2, initiations=1),
            "Bob": ParticipantMetrics(name="Bob", message_count=4, initiations=1),
        },
        total_messages=6,
        logistics_drift_points=[],
        imbalance_ratio=2.0,
    )
    resolved = patterns._resolve_user(conv, result, None)
    assert resolved == "Ana"  # fewer messages


# ── patterns._serialize_participant ───────────────────────────────────────────

def test_serialize_participant_none():
    assert patterns._serialize_participant(None) == {}


def test_serialize_participant_values():
    pm = ParticipantMetrics(name="Ana", message_count=5, word_count=15, question_count=2, initiations=3)
    pm.response_times_seconds = [60.0, 120.0]
    serialized = patterns._serialize_participant(pm)
    assert serialized["message_count"] == 5
    assert serialized["avg_words_per_message"] == 3.0
    assert serialized["initiations"] == 3


# ── patterns.analyze_multi ────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_analyze_multi():
    chats = [("chat_1", _conv(), _metrics())]
    with patch("app.services.patterns.tone.analyze", new=AsyncMock(return_value=_TONE_RESPONSE)), \
         patch.object(patterns._client.messages, "create", new=AsyncMock(
             return_value=_make_claude_response(_PATTERNS_RESPONSE)
         )):
        result = await patterns.analyze_multi(chats)
    assert result["chats_analyzed"] == 1
    assert "chat_1" in result["per_chat"]
    assert result["recurring_patterns"] == ["initiates often"]


@pytest.mark.asyncio
async def test_analyze_multi_with_context_and_user():
    chats = [("chat_1", _conv(), _metrics())]
    with patch("app.services.patterns.tone.analyze", new=AsyncMock(return_value=_TONE_RESPONSE)), \
         patch.object(patterns._client.messages, "create", new=AsyncMock(
             return_value=_make_claude_response(_PATTERNS_RESPONSE)
         )) as mock_create:
        await patterns.analyze_multi(chats, context="Some context", user_name="Ana")
    user_msg = mock_create.call_args.kwargs["messages"][0]["content"]
    assert "Some context" in user_msg
