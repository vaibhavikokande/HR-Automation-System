import enum
import uuid

from sqlalchemy import JSON, Boolean, Enum, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPKMixin


class ResumeSource(str, enum.Enum):
    MANUAL_IMPORT = "manual_import"
    API = "api"


class Resume(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "resumes"

    candidate_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("candidates.id"), nullable=False)
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("job_descriptions.id"), nullable=False)
    file_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    parsed_json: Mapped[dict] = mapped_column(JSON, default=dict)
    source: Mapped[ResumeSource] = mapped_column(Enum(ResumeSource), default=ResumeSource.MANUAL_IMPORT)
    ocr_used: Mapped[bool] = mapped_column(Boolean, default=False)
