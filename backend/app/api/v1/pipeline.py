import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.models.pipeline_status import PipelineStage, PipelineStatus
from app.db.models.user import User, UserRole
from app.db.session import get_db

router = APIRouter(prefix="/pipeline", tags=["pipeline"])


class PipelineStageUpdate(BaseModel):
    status: PipelineStage


class PipelineStatusOut(BaseModel):
    candidate_id: uuid.UUID
    job_id: uuid.UUID
    status: PipelineStage

    model_config = {"from_attributes": True}


@router.patch("/{candidate_id}/{job_id}", response_model=PipelineStatusOut, status_code=201)
def update_pipeline_stage(
    candidate_id: uuid.UUID,
    job_id: uuid.UUID,
    payload: PipelineStageUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN, UserRole.INTERVIEWER)),
) -> PipelineStatus:
    entry = PipelineStatus(candidate_id=candidate_id, job_id=job_id, status=payload.status, updated_by=user.id)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


@router.get("/{job_id}", response_model=list[PipelineStatusOut])
def list_pipeline_for_job(
    job_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN, UserRole.INTERVIEWER)),
) -> list[PipelineStatus]:
    return list(
        db.scalars(select(PipelineStatus).where(PipelineStatus.job_id == job_id).order_by(PipelineStatus.created_at))
    )
