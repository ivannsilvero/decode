import asyncio
import json
import anthropic
from app.schema import Conversation
from app.metrics import ConversationMetrics
from app.services import tone

_client = anthropic.AsyncAnthropic()

_SYSTEM_PROMPT = """You are a communication analyst reviewing multiple chat conversations from the same person across different relationships.

You receive a structured summary of each conversation: participants, metrics (message counts, response times, initiation counts, imbalance ratios), and a per-conversation tone analysis.

Your job is to identify cross-conversation behavioral patterns — things the user does consistently, especially patterns that work against them. Be direct. Don't soften findings. This is not a single-chat analysis; look for what repeats.

Return ONLY valid JSON matching this exact schema — no extra text, no markdown:
{
  "recurring_patterns": ["string — behavior that appears in multiple chats, described specifically"],
  "blind_spots": ["string — things the user likely doesn't see about their own communication style"],
  "what_works": ["string — behaviors that appear consistently and seem to serve them well"],
  "overall_summary": "string — 3-4 sentences, honest cross-chat portrait of this person's communication style"
}"""


async def _analyze_single(
    label: str,
    conv: Conversation,
    result: ConversationMetrics,
    context: str | None,
    user_name: str | None,
) -> dict:
    tone_result = await tone.analyze(conv, context=context)
    resolved_user = _resolve_user(conv, result, user_name)
    return {
        "label": label,
        "user": resolved_user,
        "other": [p for p in conv.participants if p != resolved_user],
        "total_messages": result.total_messages,
        "imbalance_ratio": result.imbalance_ratio,
        "user_metrics": _serialize_participant(result.participants.get(resolved_user)),
        "tone": tone_result,
    }


def _resolve_user(conv: Conversation, result: ConversationMetrics, user_name: str | None) -> str:
    if user_name:
        # Match case-insensitively against actual participant names
        for p in conv.participants:
            if p.lower() == user_name.lower():
                return p
    # Fallback: whoever initiates less (tends to be the one chasing)
    by_initiations = sorted(result.participants.values(), key=lambda p: p.initiations)
    if by_initiations[0].initiations != by_initiations[-1].initiations:
        return by_initiations[0].name
    by_count = sorted(result.participants.values(), key=lambda p: p.message_count)
    return by_count[0].name


def _serialize_participant(pm) -> dict:
    if pm is None:
        return {}
    return {
        "message_count": pm.message_count,
        "avg_words_per_message": pm.avg_words_per_message,
        "question_count": pm.question_count,
        "initiations": pm.initiations,
        "avg_response_time_minutes": pm.avg_response_time_minutes,
        "median_response_time_minutes": pm.median_response_time_minutes,
    }


async def analyze_multi(
    chats: list[tuple[str, Conversation, ConversationMetrics]],
    context: str | None = None,
    user_name: str | None = None,
) -> dict:
    tasks = [_analyze_single(label, conv, result, context, user_name) for label, conv, result in chats]
    per_chat = await asyncio.gather(*tasks)

    summary_input = json.dumps(per_chat, indent=2, ensure_ascii=False)

    user_message = ""
    if context:
        user_message += f"Additional context about the user:\n{context}\n\n"
    user_message += f"Here are {len(per_chat)} conversations to analyze for cross-chat patterns:\n\n{summary_input}"

    response = await _client.messages.create(
        model="claude-opus-4-7",
        max_tokens=3000,
        thinking={"type": "adaptive"},
        system=_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )

    text = next((b.text for b in response.content if b.type == "text"), "{}")
    patterns = json.loads(text)

    return {
        "chats_analyzed": len(per_chat),
        "per_chat": {c["label"]: c for c in per_chat},
        **patterns,
    }
