import uuid
from datetime import datetime

from pydantic import BaseModel


class JobDescriptionOut(BaseModel):
    id: uuid.UUID
    title: str
    required_skills: list[str]
    preferred_skills: list[str]
    experience_min: int | None
    experience_max: int | None
    location: str | None
    education: str | None
    notice_period_days: int | None
    keywords: list[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class JobDescriptionExtracted(BaseModel):
    """Structured fields the LLM extracts from a raw JD text."""

    title: str
    required_skills: list[str] = []
    preferred_skills: list[str] = []
    experience_min: int | None = None
    experience_max: int | None = None
    location: str | None = None
    education: str | None = None
    notice_period_days: int | None = None
    keywords: list[str] = []
