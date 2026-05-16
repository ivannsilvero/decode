import json
from datetime import datetime, timezone
from app.schema import Conversation, Message, Platform

_MEDIA_KEYS = {"photos", "videos", "audio_files", "gifs", "clips", "files"}
_SKIP_TYPES = {"Unsubscribe"}


def parse(text: str) -> Conversation:
    data = json.loads(text)

    participants = [p["name"] for p in data.get("participants", [])]
    raw_messages = data.get("messages", [])

    messages: list[Message] = []
    for raw in reversed(raw_messages):  # export is newest-first
        if raw.get("type") in _SKIP_TYPES:
            continue
        msg = _build(raw, len(messages))
        if msg is not None:
            messages.append(msg)

    return Conversation(
        platform=Platform.INSTAGRAM,
        participants=sorted(participants),
        messages=messages,
    )


def _build(raw: dict, idx: int) -> Message | None:
    sender = _decode(raw.get("sender_name", ""))
    timestamp_ms = raw.get("timestamp_ms")
    if not sender or timestamp_ms is None:
        return None

    timestamp = datetime.fromtimestamp(timestamp_ms / 1000, tz=timezone.utc).replace(tzinfo=None)
    content = _decode(raw.get("content", ""))
    is_deleted = raw.get("is_unsent", False)
    is_media = any(k in raw for k in _MEDIA_KEYS) or raw.get("type") == "Share"

    if not content and not is_media and not is_deleted:
        return None

    return Message(
        id=idx,
        platform=Platform.INSTAGRAM,
        sender=sender,
        timestamp=timestamp,
        content=content,
        is_deleted=is_deleted,
        is_media=is_media,
    )


def _decode(text: str) -> str:
    # Instagram encodes non-ASCII as latin-1 bytes in older exports
    try:
        return text.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text
