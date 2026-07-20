import uuid
from datetime import datetime

from pydantic import BaseModel


class SearchHistoryOut(BaseModel):
    id: uuid.UUID
    job_id: uuid.UUID
    query: str
    run_at: datetime
    candidates_downloaded: int
    shortlisted: int
    rejected: int

    model_config = {"from_attributes": True}
