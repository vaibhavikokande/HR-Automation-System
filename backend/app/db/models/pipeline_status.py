import enum
import uuid

from sqlalchemy import Enum, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPKMixin


class PipelineStage(str, enum.Enum):
    APPLIED = "applied"
    RESUME_DOWNLOADED = "resume_downloaded"
    PARSED = "parsed"
    MATCHED = "matched"
    SHORTLISTED = "shortlisted"
    INTERVIEW_SCHEDULED = "interview_scheduled"
    INTERVIEW_COMPLETED = "interview_completed"
    SELECTED = "selected"
    OFFER_SENT = "offer_sent"
    JOINED = "joined"
    REJECTED = "rejected"


class PipelineStatus(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "pipeline_statuses"

    candidate_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("candidates.id"), nullable=False)
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("job_descriptions.id"), nullable=False)
    status: Mapped[PipelineStage] = mapped_column(Enum(PipelineStage), nullable=False)
    updated_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
