import re
from datetime import datetime
from app.schema import Conversation, Message, Platform

# matches: [DD/MM/YYYY, HH:MM:SS] Sender: content
_MSG_PATTERN = re.compile(
    r"\[(\d{2}/\d{2}/\d{4}), (\d{2}:\d{2}:\d{2})\] ([^:]+): (.*)"
)
_MEDIA_CONTENT = "<Media omitted>"


def parse(text: str) -> Conversation:
    messages: list[Message] = []
    participants: set[str] = set()
    current: dict | None = None

    for line in text.splitlines():
        match = _MSG_PATTERN.match(line)
        if match:
            if current:
                messages.append(_build(current, len(messages)))
            date_str, time_str, sender, content = match.groups()
            sender = sender.strip()
            if "end-to-end encrypted" in content:
                current = None
                continue
            participants.add(sender)
            current = {"sender": sender, "date": date_str, "time": time_str, "content": content}
        elif current:
            current["content"] += "\n" + line

    if current:
        messages.append(_build(current, len(messages)))

    return Conversation(
        platform=Platform.WHATSAPP,
        participants=sorted(participants),
        messages=messages,
    )


def _build(raw: dict, idx: int) -> Message:
    timestamp = datetime.strptime(
        f"{raw['date']} {raw['time']}", "%d/%m/%Y %H:%M:%S"
    )
    content = raw["content"].strip()
    is_deleted = content in ("This message was deleted", "You deleted this message")
    is_media = content == _MEDIA_CONTENT or content.endswith("(file attached)")

    return Message(
        id=idx,
        platform=Platform.WHATSAPP,
        sender=raw["sender"],
        timestamp=timestamp,
        content=content,
        is_deleted=is_deleted,
        is_media=is_media,
    )
