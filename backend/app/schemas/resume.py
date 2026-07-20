import uuid

from pydantic import BaseModel


class ResumeExtracted(BaseModel):
    """Structured fields the LLM extracts from resume text."""

    name: str | None = None
    email: str | None = None
    phone: str | None = None
    total_experience_years: float | None = None
    skills: list[str] = []
    education: str | None = None
    projects: list[str] = []
    certifications: list[str] = []
    current_company: str | None = None
    current_location: str | None = None
    expected_salary: float | None = None
    notice_period_days: int | None = None


class ResumeOut(BaseModel):
    id: uuid.UUID
    candidate_id: uuid.UUID
    job_id: uuid.UUID
    file_path: str
    parsed_json: dict
    ocr_used: bool

    model_config = {"from_attributes": True}
