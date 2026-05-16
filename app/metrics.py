from dataclasses import dataclass, field
from datetime import timedelta
from app.schema import Conversation, Message

_CONVERSATION_GAP = timedelta(hours=4)


@dataclass
class ParticipantMetrics:
    name: str
    message_count: int = 0
    word_count: int = 0
    question_count: int = 0
    initiations: int = 0
    response_times_seconds: list[float] = field(default_factory=list)

    @property
    def avg_words_per_message(self) -> float:
        if self.message_count == 0:
            return 0.0
        return round(self.word_count / self.message_count, 1)

    @property
    def avg_response_time_minutes(self) -> float | None:
        if not self.response_times_seconds:
            return None
        return round(sum(self.response_times_seconds) / len(self.response_times_seconds) / 60, 1)

    @property
    def median_response_time_minutes(self) -> float | None:
        if not self.response_times_seconds:
            return None
        sorted_times = sorted(self.response_times_seconds)
        mid = len(sorted_times) // 2
        median = sorted_times[mid] if len(sorted_times) % 2 else (sorted_times[mid - 1] + sorted_times[mid]) / 2
        return round(median / 60, 1)


@dataclass
class ConversationMetrics:
    participants: dict[str, ParticipantMetrics]
    total_messages: int
    logistics_drift_points: list[str]
    imbalance_ratio: float


def compute(conv: Conversation) -> ConversationMetrics:
    messages = [m for m in conv.messages if not m.is_media and not m.is_deleted]

    participant_metrics = {p: ParticipantMetrics(name=p) for p in conv.participants}

    _compute_basic_stats(messages, participant_metrics)
    _compute_response_times(messages, participant_metrics)
    _compute_initiations(messages, participant_metrics)
    logistics_points = _detect_logistics_drift(messages)

    counts = [pm.message_count for pm in participant_metrics.values()]
    imbalance = round(max(counts) / min(counts), 2) if min(counts) > 0 else 0.0

    return ConversationMetrics(
        participants=participant_metrics,
        total_messages=len(messages),
        logistics_drift_points=logistics_points,
        imbalance_ratio=imbalance,
    )


def _compute_basic_stats(messages: list[Message], metrics: dict[str, ParticipantMetrics]) -> None:
    for m in messages:
        pm = metrics[m.sender]
        pm.message_count += 1
        pm.word_count += len(m.content.split())
        if "?" in m.content:
            pm.question_count += 1


def _compute_response_times(messages: list[Message], metrics: dict[str, ParticipantMetrics]) -> None:
    for i in range(1, len(messages)):
        prev, curr = messages[i - 1], messages[i]
        if prev.sender == curr.sender:
            continue
        gap = (curr.timestamp - prev.timestamp).total_seconds()
        if gap > _CONVERSATION_GAP.total_seconds():
            continue
        metrics[curr.sender].response_times_seconds.append(gap)


def _compute_initiations(messages: list[Message], metrics: dict[str, ParticipantMetrics]) -> None:
    if not messages:
        return
    metrics[messages[0].sender].initiations += 1
    for i in range(1, len(messages)):
        gap = messages[i].timestamp - messages[i - 1].timestamp
        if gap > _CONVERSATION_GAP:
            metrics[messages[i].sender].initiations += 1


_LOGISTICS_KEYWORDS = {
    "when", "what time", "where", "free", "available", "meet", "plan",
    "schedule", "tomorrow", "weekend", "tonight", "monday", "tuesday",
    "wednesday", "thursday", "friday", "saturday", "sunday",
    "cuando", "mañana", "finde", "semana", "quedamos", "libre", "planes",
}


def _detect_logistics_drift(messages: list[Message]) -> list[str]:
    drift_points = []
    for m in messages:
        lower = m.content.lower()
        if any(kw in lower for kw in _LOGISTICS_KEYWORDS):
            drift_points.append(
                f"[{m.timestamp.strftime('%Y-%m-%d %H:%M')}] {m.sender}: {m.content[:80]}"
            )
    return drift_points
