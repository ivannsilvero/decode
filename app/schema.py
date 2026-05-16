from datetime import datetime
from enum import Enum
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class Platform(str, Enum):
    WHATSAPP = "whatsapp"
    INSTAGRAM = "instagram"


class Message(CamelModel):
    id: int
    platform: Platform
    sender: str
    timestamp: datetime
    content: str
    is_deleted: bool = False
    is_media: bool = False


class Conversation(CamelModel):
    platform: Platform
    participants: list[str]
    messages: list[Message]
