import uuid

from pydantic import BaseModel

from app.db.models.match_score import PriorityLevel


class MatchScoreOut(BaseModel):
    id: uuid.UUID
    resume_id: uuid.UUID
    job_id: uuid.UUID
    candidate_id: uuid.UUID
    candidate_name: str
    skill_match: float
    experience_match: float
    education_match: float
    location_match: float
    notice_match: float
    overall_score: float
    rationale: str
    priority: PriorityLevel

    model_config = {"from_attributes": True}
