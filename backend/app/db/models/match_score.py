import enum
import uuid

from sqlalchemy import Enum, Float, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPKMixin


class PriorityLevel(str, enum.Enum):
    P1 = "P1"  # interview tomorrow
    P2 = "P2"  # interview this week
    P3 = "P3"  # keep in pipeline


class MatchScore(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "match_scores"

    resume_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("resumes.id"), nullable=False)
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("job_descriptions.id"), nullable=False)

    skill_match: Mapped[float] = mapped_column(Float, nullable=False)
    experience_match: Mapped[float] = mapped_column(Float, nullable=False)
    education_match: Mapped[float] = mapped_column(Float, nullable=False)
    location_match: Mapped[float] = mapped_column(Float, nullable=False)
    notice_match: Mapped[float] = mapped_column(Float, nullable=False)
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)

    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[PriorityLevel] = mapped_column(Enum(PriorityLevel), nullable=False)
