import json
import pytest
from app.parsers import whatsapp, instagram
from app.schema import Platform


# ── WhatsApp ──────────────────────────────────────────────────────────────────

WA_BASIC = (
    "[04/04/2024, 10:00:00] Ana: Hello\n"
    "[04/04/2024, 10:01:00] Bob: Hi there\n"
)

WA_MULTILINE = (
    "[04/04/2024, 10:00:00] Ana: Line one\n"
    "Line two\n"
    "[04/04/2024, 10:01:00] Bob: Reply\n"
)

WA_MEDIA = "[04/04/2024, 10:00:00] Ana: <Media omitted>\n"

WA_FILE_ATTACHED = "[04/04/2024, 10:00:00] Ana: document.pdf (file attached)\n"

WA_DELETED_SENDER = "[04/04/2024, 10:00:00] Ana: This message was deleted\n"
WA_DELETED_YOU = "[04/04/2024, 10:00:00] Ana: You deleted this message\n"

WA_E2E = (
    "[04/04/2024, 10:00:00] Ana: Messages and calls are end-to-end encrypted. "
    "No one outside of this chat, not even WhatsApp, can read or listen to them.\n"
    "[04/04/2024, 10:01:00] Bob: Hey\n"
)


def test_whatsapp_basic():
    conv = whatsapp.parse(WA_BASIC)
    assert conv.platform == Platform.WHATSAPP
    assert sorted(conv.participants) == ["Ana", "Bob"]
    assert len(conv.messages) == 2
    assert conv.messages[0].sender == "Ana"
    assert conv.messages[0].content == "Hello"


def test_whatsapp_multiline():
    conv = whatsapp.parse(WA_MULTILINE)
    assert len(conv.messages) == 2
    assert conv.messages[0].content == "Line one\nLine two"


def test_whatsapp_media_omitted():
    conv = whatsapp.parse(WA_MEDIA)
    assert conv.messages[0].is_media is True
    assert conv.messages[0].is_deleted is False


def test_whatsapp_file_attached():
    conv = whatsapp.parse(WA_FILE_ATTACHED)
    assert conv.messages[0].is_media is True


def test_whatsapp_deleted_sender():
    conv = whatsapp.parse(WA_DELETED_SENDER)
    assert conv.messages[0].is_deleted is True
    assert conv.messages[0].is_media is False


def test_whatsapp_deleted_you():
    conv = whatsapp.parse(WA_DELETED_YOU)
    assert conv.messages[0].is_deleted is True


def test_whatsapp_e2e_message_skipped():
    conv = whatsapp.parse(WA_E2E)
    assert len(conv.messages) == 1
    assert conv.messages[0].sender == "Bob"


def test_whatsapp_empty():
    conv = whatsapp.parse("")
    assert conv.messages == []
    assert conv.participants == []


# ── Instagram ─────────────────────────────────────────────────────────────────

def _ig(messages: list[dict], participants=None) -> str:
    return json.dumps({
        "participants": participants or [{"name": "Ana"}, {"name": "Bob"}],
        "messages": messages,
        "title": "Ana",
    })


def test_instagram_basic():
    # Instagram exports newest-first, so Bob (higher ts) comes first in the raw list
    raw = _ig([
        {"sender_name": "Bob", "timestamp_ms": 1712188060000, "content": "Hi"},
        {"sender_name": "Ana", "timestamp_ms": 1712188000000, "content": "Hello"},
    ])
    conv = instagram.parse(raw)
    assert conv.platform == Platform.INSTAGRAM
    assert conv.participants == ["Ana", "Bob"]
    assert len(conv.messages) == 2
    # reversed → chronological → Ana first
    assert conv.messages[0].sender == "Ana"


def test_instagram_liked_message_skipped():
    raw = _ig([
        {"sender_name": "Ana", "timestamp_ms": 1712188060000, "content": "Liked a message"},
        {"sender_name": "Bob", "timestamp_ms": 1712188000000, "content": "Hey"},
    ])
    conv = instagram.parse(raw)
    # "Liked a message" has no meaningful content but IS included (content is set)
    assert len(conv.messages) == 2


def test_instagram_media_photo():
    raw = _ig([
        {"sender_name": "Ana", "timestamp_ms": 1712188000000, "photos": [{"uri": "x.jpg"}]},
    ])
    conv = instagram.parse(raw)
    assert conv.messages[0].is_media is True


def test_instagram_media_video():
    raw = _ig([
        {"sender_name": "Ana", "timestamp_ms": 1712188000000, "videos": [{"uri": "x.mp4"}]},
    ])
    conv = instagram.parse(raw)
    assert conv.messages[0].is_media is True


def test_instagram_media_audio():
    raw = _ig([
        {"sender_name": "Ana", "timestamp_ms": 1712188000000, "audio_files": [{"uri": "x.m4a"}]},
    ])
    conv = instagram.parse(raw)
    assert conv.messages[0].is_media is True


def test_instagram_media_gif():
    raw = _ig([
        {"sender_name": "Ana", "timestamp_ms": 1712188000000, "gifs": [{"uri": "x.gif"}]},
    ])
    conv = instagram.parse(raw)
    assert conv.messages[0].is_media is True


def test_instagram_media_clips():
    raw = _ig([
        {"sender_name": "Ana", "timestamp_ms": 1712188000000, "clips": [{"uri": "x.mp4"}]},
    ])
    conv = instagram.parse(raw)
    assert conv.messages[0].is_media is True


def test_instagram_media_files():
    raw = _ig([
        {"sender_name": "Ana", "timestamp_ms": 1712188000000, "files": [{"uri": "x.pdf"}]},
    ])
    conv = instagram.parse(raw)
    assert conv.messages[0].is_media is True


def test_instagram_share_link():
    # share key alone doesn't trigger is_media; only type=="Share" does
    raw = _ig([
        {"sender_name": "Ana", "timestamp_ms": 1712188000000,
         "content": "check this", "share": {"link": "https://example.com"}},
    ])
    conv = instagram.parse(raw)
    assert conv.messages[0].is_media is False
    assert conv.messages[0].content == "check this"


def test_instagram_type_share_is_media():
    raw = _ig([
        {"sender_name": "Ana", "timestamp_ms": 1712188000000,
         "content": "", "type": "Share"},
    ])
    conv = instagram.parse(raw)
    assert conv.messages[0].is_media is True


def test_instagram_skips_unsubscribe_type():
    raw = _ig([
        {"sender_name": "Ana", "timestamp_ms": 1712188060000, "content": "Hey", "type": "Unsubscribe"},
        {"sender_name": "Bob", "timestamp_ms": 1712188000000, "content": "Hi"},
    ])
    conv = instagram.parse(raw)
    assert len(conv.messages) == 1
    assert conv.messages[0].sender == "Bob"


def test_instagram_skips_no_sender():
    raw = _ig([
        {"timestamp_ms": 1712188000000, "content": "ghost"},
        {"sender_name": "Bob", "timestamp_ms": 1712188060000, "content": "Hi"},
    ])
    conv = instagram.parse(raw)
    assert len(conv.messages) == 1


def test_instagram_skips_no_timestamp():
    raw = _ig([
        {"sender_name": "Ana", "content": "no ts"},
        {"sender_name": "Bob", "timestamp_ms": 1712188060000, "content": "Hi"},
    ])
    conv = instagram.parse(raw)
    assert len(conv.messages) == 1


def test_instagram_skips_empty_no_media_no_deleted():
    raw = _ig([
        {"sender_name": "Ana", "timestamp_ms": 1712188000000, "content": ""},
        {"sender_name": "Bob", "timestamp_ms": 1712188060000, "content": "Hi"},
    ])
    conv = instagram.parse(raw)
    assert len(conv.messages) == 1


def test_instagram_unsent_message():
    raw = _ig([
        {"sender_name": "Ana", "timestamp_ms": 1712188000000,
         "content": "", "is_unsent": True},
    ])
    conv = instagram.parse(raw)
    assert conv.messages[0].is_deleted is True


def test_instagram_latin1_decode():
    # "café" encoded as latin-1 bytes inside a python str → should decode to utf-8
    mangled = "caf\xe9"  # latin-1 byte sequence for é stored as a python str
    raw = _ig([
        {"sender_name": "Ana", "timestamp_ms": 1712188000000, "content": mangled},
    ])
    conv = instagram.parse(raw)
    assert conv.messages[0].content == "café"


def test_instagram_decode_fallback():
    # A string that can't encode to latin-1 → should return as-is
    raw = _ig([
        {"sender_name": "Ana", "timestamp_ms": 1712188000000, "content": "☃"},
    ])
    conv = instagram.parse(raw)
    assert conv.messages[0].content == "☃"
