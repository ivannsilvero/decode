from fastapi import APIRouter, UploadFile, Form
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel
from app.parsers import whatsapp, instagram
from app.schema import Platform
from app import metrics
from app.services import tone

router = APIRouter(prefix="/api/v1", tags=["v1"])


class CamelModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class ParticipantResponse(CamelModel):
    message_count: int
    avg_words_per_message: float
    question_count: int
    initiations: int
    avg_response_time_minutes: float | None
    median_response_time_minutes: float | None


class ToneParticipantAnalysis(CamelModel):
    tone: str
    investment_level: str
    notable_behaviors: list[str]


class ToneAnalysis(CamelModel):
    overall_tone: str
    emotional_polarity: str
    engagement_balance: str
    red_flags: list[str]
    green_flags: list[str]
    pattern_summary: str
    per_participant: dict[str, ToneParticipantAnalysis]


class AnalyzeResponse(CamelModel):
    platform: Platform
    participants: list[str]
    total_messages: int
    imbalance_ratio: float
    per_participant: dict[str, ParticipantResponse]
    logistics_drift_points: list[str]
    tone_analysis: ToneAnalysis


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze(
    platform: Platform = Form(...),
    file: UploadFile = Form(...),
    context: str | None = Form(None),
) -> AnalyzeResponse:
    raw = (await file.read()).decode("utf-8")

    if platform == Platform.WHATSAPP:
        conv = whatsapp.parse(raw)
    else:
        conv = instagram.parse(raw)

    result = metrics.compute(conv)
    tone_result = await tone.analyze(conv, context=context)

    return AnalyzeResponse(
        platform=conv.platform,
        participants=conv.participants,
        total_messages=result.total_messages,
        imbalance_ratio=result.imbalance_ratio,
        per_participant={
            name: ParticipantResponse(
                message_count=pm.message_count,
                avg_words_per_message=pm.avg_words_per_message,
                question_count=pm.question_count,
                initiations=pm.initiations,
                avg_response_time_minutes=pm.avg_response_time_minutes,
                median_response_time_minutes=pm.median_response_time_minutes,
            )
            for name, pm in result.participants.items()
        },
        logistics_drift_points=result.logistics_drift_points,
        tone_analysis=ToneAnalysis(**tone_result),
    )
