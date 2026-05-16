from datetime import datetime, timedelta
import pytest
from app.schema import Conversation, Message, Platform
from app import metrics


def _msg(id, sender, ts, content="hello", is_media=False, is_deleted=False):
    return Message(
        id=id,
        platform=Platform.WHATSAPP,
        sender=sender,
        timestamp=ts,
        content=content,
        is_media=is_media,
        is_deleted=is_deleted,
    )


def _conv(messages, participants=None):
    senders = participants or sorted({m.sender for m in messages})
    return Conversation(platform=Platform.WHATSAPP, participants=senders, messages=messages)


BASE = datetime(2024, 4, 4, 10, 0, 0)


def test_basic_counts():
    msgs = [
        _msg(0, "Ana", BASE, "hello?"),
        _msg(1, "Bob", BASE + timedelta(minutes=5), "hi"),
        _msg(2, "Ana", BASE + timedelta(minutes=10), "how are you"),
    ]
    result = metrics.compute(_conv(msgs))
    assert result.total_messages == 3
    assert result.participants["Ana"].message_count == 2
    assert result.participants["Bob"].message_count == 1
    assert result.participants["Ana"].question_count == 1
    assert result.participants["Bob"].question_count == 0


def test_word_count():
    msgs = [_msg(0, "Ana", BASE, "one two three")]
    result = metrics.compute(_conv(msgs))
    assert result.participants["Ana"].avg_words_per_message == 3.0


def test_media_and_deleted_excluded():
    msgs = [
        _msg(0, "Ana", BASE, is_media=True),
        _msg(1, "Ana", BASE + timedelta(minutes=1), is_deleted=True),
        _msg(2, "Bob", BASE + timedelta(minutes=2), "real message"),
    ]
    result = metrics.compute(_conv(msgs, ["Ana", "Bob"]))
    assert result.total_messages == 1
    assert result.participants["Ana"].message_count == 0


def test_response_time_basic():
    msgs = [
        _msg(0, "Ana", BASE),
        _msg(1, "Bob", BASE + timedelta(minutes=10)),
    ]
    result = metrics.compute(_conv(msgs))
    assert result.participants["Bob"].avg_response_time_minutes == 10.0
    assert result.participants["Bob"].median_response_time_minutes == 10.0


def test_response_time_same_sender_skipped():
    msgs = [
        _msg(0, "Ana", BASE),
        _msg(1, "Ana", BASE + timedelta(minutes=5)),
        _msg(2, "Bob", BASE + timedelta(minutes=10)),
    ]
    result = metrics.compute(_conv(msgs))
    # Bob responded 10 min after Ana's second message
    assert result.participants["Bob"].avg_response_time_minutes == 5.0


def test_response_time_gap_exceeds_threshold():
    msgs = [
        _msg(0, "Ana", BASE),
        _msg(1, "Bob", BASE + timedelta(hours=5)),  # > 4h gap → new conversation
    ]
    result = metrics.compute(_conv(msgs))
    assert result.participants["Bob"].avg_response_time_minutes is None


def test_response_time_none_when_no_responses():
    msgs = [_msg(0, "Ana", BASE)]
    result = metrics.compute(_conv(msgs, ["Ana", "Bob"]))
    assert result.participants["Ana"].avg_response_time_minutes is None
    assert result.participants["Ana"].median_response_time_minutes is None


def test_median_even_count():
    msgs = [
        _msg(0, "Ana", BASE),
        _msg(1, "Bob", BASE + timedelta(minutes=10)),
        _msg(2, "Ana", BASE + timedelta(minutes=20)),
        _msg(3, "Bob", BASE + timedelta(minutes=40)),
    ]
    result = metrics.compute(_conv(msgs))
    # Bob responded at 10 min and 20 min → median = 15
    assert result.participants["Bob"].median_response_time_minutes == 15.0


def test_initiations():
    msgs = [
        _msg(0, "Ana", BASE),                            # Ana initiates
        _msg(1, "Bob", BASE + timedelta(minutes=5)),
        _msg(2, "Ana", BASE + timedelta(hours=5)),        # new thread (>4h) → Ana initiates again
        _msg(3, "Bob", BASE + timedelta(hours=5, minutes=2)),
    ]
    result = metrics.compute(_conv(msgs))
    assert result.participants["Ana"].initiations == 2
    assert result.participants["Bob"].initiations == 0


def test_initiations_empty():
    result = metrics.compute(_conv([], ["Ana", "Bob"]))
    assert result.participants["Ana"].initiations == 0


def test_imbalance_ratio():
    msgs = [
        _msg(0, "Ana", BASE, "a"),
        _msg(1, "Ana", BASE + timedelta(minutes=1), "b"),
        _msg(2, "Bob", BASE + timedelta(minutes=2), "c"),
    ]
    result = metrics.compute(_conv(msgs))
    assert result.imbalance_ratio == 2.0


def test_imbalance_ratio_zero_messages():
    # One participant has 0 messages → should return 0.0, not divide by zero
    msgs = [_msg(0, "Ana", BASE, "hi")]
    result = metrics.compute(_conv(msgs, ["Ana", "Bob"]))
    assert result.imbalance_ratio == 0.0


def test_logistics_drift_detected():
    msgs = [
        _msg(0, "Ana", BASE, "are you free tomorrow?"),
        _msg(1, "Bob", BASE + timedelta(minutes=1), "let's meet saturday"),
    ]
    result = metrics.compute(_conv(msgs))
    assert len(result.logistics_drift_points) == 2


def test_logistics_drift_no_match():
    msgs = [
        _msg(0, "Ana", BASE, "i love this song"),
        _msg(1, "Bob", BASE + timedelta(minutes=1), "me too"),
    ]
    result = metrics.compute(_conv(msgs))
    assert result.logistics_drift_points == []


def test_logistics_drift_spanish_keywords():
    msgs = [_msg(0, "Ana", BASE, "quedamos mañana?")]
    result = metrics.compute(_conv(msgs))
    assert len(result.logistics_drift_points) == 1


def test_avg_words_per_message_zero_messages():
    from app.metrics import ParticipantMetrics
    pm = ParticipantMetrics(name="Ana")
    assert pm.avg_words_per_message == 0.0
