from fastapi import APIRouter, UploadFile, Form
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel
from app.parsers import whatsapp
from app.schema import Platform
from app import metrics
from app.services import patterns

router = APIRouter(prefix="/api/v1", tags=["v1"])


class CamelModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class MultiAnalyzeResponse(CamelModel):
    chats_analyzed: int
    recurring_patterns: list[str]
    blind_spots: list[str]
    what_works: list[str]
    overall_summary: str
    per_chat: dict


@router.post("/analyze/multi", response_model=MultiAnalyzeResponse)
async def analyze_multi(
    files: list[UploadFile] = Form(...),
    context: str | None = Form(None),
    user: str | None = Form(None),
) -> MultiAnalyzeResponse:
    chats = []
    for f in files:
        raw = (await f.read()).decode("utf-8")
        conv = whatsapp.parse(raw)
        result = metrics.compute(conv)
        label = f.filename or f"chat_{len(chats) + 1}"
        chats.append((label, conv, result))

    result = await patterns.analyze_multi(chats, context=context, user_name=user)

    return MultiAnalyzeResponse(**result)
