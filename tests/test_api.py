import json
from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services import tone, patterns


client = TestClient(app)

_TONE_RESPONSE = {
    "overall_tone": "warm",
    "emotional_polarity": "positive",
    "engagement_balance": "balanced",
    "red_flags": [],
    "green_flags": [],
    "pattern_summary": "Fine.",
    "per_participant": {
        "Ana": {"tone": "warm", "investment_level": "high", "notable_behaviors": []},
        "Bob": {"tone": "warm", "investment_level": "medium", "notable_behaviors": []},
    },
}

_PATTERNS_RESPONSE = {
    "recurring_patterns": [],
    "blind_spots": [],
    "what_works": [],
    "overall_summary": "OK.",
}

WA_CHAT = (
    "[04/04/2024, 10:00:00] Ana: hello\n"
    "[04/04/2024, 10:05:00] Bob: hi there\n"
)

IG_CHAT = json.dumps({
    "participants": [{"name": "Ana"}, {"name": "Bob"}],
    "messages": [
        {"sender_name": "Bob", "timestamp_ms": 1712188060000, "content": "hi"},
        {"sender_name": "Ana", "timestamp_ms": 1712188000000, "content": "hello"},
    ],
    "title": "Ana",
})


def _mock_tone():
    return patch("app.api.v1.analyze.tone.analyze", new=AsyncMock(return_value=_TONE_RESPONSE))


# ── /health ───────────────────────────────────────────────────────────────────

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


# ── POST /api/v1/analyze — whatsapp ──────────────────────────────────────────

def test_analyze_whatsapp():
    with _mock_tone():
        r = client.post(
            "/api/v1/analyze",
            data={"platform": "whatsapp"},
            files={"file": ("chat.txt", WA_CHAT, "text/plain")},
        )
    assert r.status_code == 200
    body = r.json()
    assert body["platform"] == "whatsapp"
    assert body["totalMessages"] == 2
    assert set(body["perParticipant"].keys()) == {"Ana", "Bob"}


def test_analyze_whatsapp_with_context():
    with _mock_tone():
        r = client.post(
            "/api/v1/analyze",
            data={"platform": "whatsapp", "context": "They met at a party"},
            files={"file": ("chat.txt", WA_CHAT, "text/plain")},
        )
    assert r.status_code == 200


# ── POST /api/v1/analyze — instagram ─────────────────────────────────────────

def test_analyze_instagram():
    with _mock_tone():
        r = client.post(
            "/api/v1/analyze",
            data={"platform": "instagram"},
            files={"file": ("message_1.json", IG_CHAT, "application/json")},
        )
    assert r.status_code == 200
    body = r.json()
    assert body["platform"] == "instagram"
    assert body["totalMessages"] == 2


# ── POST /api/v1/analyze — unsupported platform ───────────────────────────────

def test_analyze_unsupported_platform():
    r = client.post(
        "/api/v1/analyze",
        data={"platform": "tinder"},
        files={"file": ("chat.txt", "anything", "text/plain")},
    )
    assert r.status_code == 422  # pydantic rejects invalid enum before handler runs


# ── POST /api/v1/analyze/multi ────────────────────────────────────────────────

def _mock_patterns():
    return patch("app.api.v1.multi.patterns.analyze_multi", new=AsyncMock(
        return_value={
            "chats_analyzed": 1,
            "recurring_patterns": [],
            "blind_spots": [],
            "what_works": [],
            "overall_summary": "OK.",
            "per_chat": {"chat.txt": {}},
        }
    ))


def test_analyze_multi():
    with _mock_patterns():
        r = client.post(
            "/api/v1/analyze/multi",
            files=[("files", ("chat.txt", WA_CHAT, "text/plain"))],
        )
    assert r.status_code == 200
    body = r.json()
    assert body["chatsAnalyzed"] == 1


def test_analyze_multi_with_context_and_user():
    with _mock_patterns():
        r = client.post(
            "/api/v1/analyze/multi",
            data={"context": "extra info", "user": "Ana"},
            files=[("files", ("chat.txt", WA_CHAT, "text/plain"))],
        )
    assert r.status_code == 200
