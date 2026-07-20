import uuid
from datetime import datetime

from pydantic import BaseModel

from app.db.models.interview_slot import InterviewSlotStatus


class TimeWindow(BaseModel):
    start: datetime
    end: datetime


class SuggestSlotsRequest(BaseModel):
    interviewer_id: uuid.UUID
    duration_minutes: int = 30
    candidate_windows: list[TimeWindow]


class SuggestedSlot(BaseModel):
    start: datetime
    end: datetime


class BookSlotRequest(BaseModel):
    interviewer_id: uuid.UUID
    start_time: datetime
    end_time: datetime


class InterviewSlotOut(BaseModel):
    id: uuid.UUID
    candidate_id: uuid.UUID
    job_id: uuid.UUID
    interviewer_id: uuid.UUID
    start_time: datetime
    end_time: datetime
    calendar_event_id: str | None
    status: InterviewSlotStatus

    model_config = {"from_attributes": True}
