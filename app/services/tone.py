import json
import anthropic
from app.schema import Conversation

_client = anthropic.AsyncAnthropic()

_SYSTEM_PROMPT = """You are a communication analyst. Given a chat conversation export and optional real-world context provided by one of the participants, analyze the communication patterns and emotional dynamics.

The optional context may include details not visible in the chat (physical interactions, body language, in-person events, feelings expressed verbally, etc.). Weight this context heavily — it often reveals intent that text alone cannot.

Return ONLY valid JSON matching this exact schema — no extra text, no markdown:
{
  "overall_tone": "string — one of: warm, neutral, cold, flirtatious, tense, playful, distant",
  "emotional_polarity": "string — one of: positive, neutral, negative, mixed",
  "engagement_balance": "string — one of: balanced, one_sided_A, one_sided_B (A is first participant alphabetically)",
  "red_flags": ["string", ...],
  "green_flags": ["string", ...],
  "pattern_summary": "string — 2-3 sentences on the communication dynamic",
  "per_participant": {
    "<name>": {
      "tone": "string — one of: warm, neutral, cold, flirtatious, tense, playful, distant",
      "investment_level": "string — one of: high, medium, low",
      "notable_behaviors": ["string", ...]
    }
  }
}

Be direct and analytical. Flag patterns that work against someone even if not obvious from a single message. Don't soften findings."""


async def analyze(conv: Conversation, context: str | None = None) -> dict:
    lines = []
    for m in conv.messages:
        if not m.is_deleted and not m.is_media:
            ts = m.timestamp.strftime("%Y-%m-%d %H:%M")
            lines.append(f"[{ts}] {m.sender}: {m.content}")

    transcript = "\n".join(lines[:500])

    user_message = ""
    if context:
        user_message += f"Additional context from the user (not in the chat):\n{context}\n\n"
    user_message += f"Analyze this conversation:\n\n{transcript}"

    response = await _client.messages.create(
        model="claude-opus-4-7",
        max_tokens=2048,
        thinking={"type": "adaptive"},
        system=_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )

    text = next((b.text for b in response.content if b.type == "text"), "{}")
    return json.loads(text)
