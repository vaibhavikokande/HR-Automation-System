import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.exceptions import NotFoundError
from app.db.models.candidate import Candidate
from app.db.models.interview_slot import InterviewSlot
from app.db.models.job_description import JobDescription
from app.db.models.user import User, UserRole
from app.db.session import get_db
from app.schemas.interview import BookSlotRequest, InterviewSlotOut, SuggestedSlot, SuggestSlotsRequest
from app.services.scheduling import SchedulingService

router = APIRouter(prefix="/job-descriptions/{job_id}", tags=["interviews"])


def _get_job_and_candidate(db: Session, job_id: uuid.UUID, candidate_id: uuid.UUID) -> tuple[JobDescription, Candidate]:
    job = db.get(JobDescription, job_id)
    if job is None:
        raise NotFoundError("Job description not found")
    candidate = db.get(Candidate, candidate_id)
    if candidate is None:
        raise NotFoundError("Candidate not found")
    return job, candidate


@router.post("/candidates/{candidate_id}/interview-slots/suggest", response_model=list[SuggestedSlot])
def suggest_interview_slots(
    job_id: uuid.UUID,
    candidate_id: uuid.UUID,
    payload: SuggestSlotsRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
) -> list[SuggestedSlot]:
    _get_job_and_candidate(db, job_id, candidate_id)

    interviewer = db.get(User, payload.interviewer_id)
    if interviewer is None:
        raise NotFoundError("Interviewer not found")

    slots = SchedulingService().suggest_slots(
        hr_email=user.email,
        interviewer_email=interviewer.email,
        candidate_windows=[(w.start, w.end) for w in payload.candidate_windows],
        duration_minutes=payload.duration_minutes,
    )
    return [SuggestedSlot(start=s, end=e) for s, e in slots]


@router.post("/candidates/{candidate_id}/interview-slots", response_model=InterviewSlotOut, status_code=201)
def book_interview_slot(
    job_id: uuid.UUID,
    candidate_id: uuid.UUID,
    payload: BookSlotRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
) -> InterviewSlot:
    job, candidate = _get_job_and_candidate(db, job_id, candidate_id)

    interviewer = db.get(User, payload.interviewer_id)
    if interviewer is None:
        raise NotFoundError("Interviewer not found")

    slot = SchedulingService().book_slot(
        db=db,
        job_id=job_id,
        candidate_id=candidate_id,
        interviewer=interviewer,
        hr_user=user,
        candidate_email=candidate.email,
        start=payload.start_time,
        end=payload.end_time,
        job_title=job.title,
    )
    db.commit()
    db.refresh(slot)
    return slot


@router.get("/interview-slots", response_model=list[InterviewSlotOut])
def list_interview_slots(
    job_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN, UserRole.INTERVIEWER)),
) -> list[InterviewSlot]:
    return list(
        db.scalars(select(InterviewSlot).where(InterviewSlot.job_id == job_id).order_by(InterviewSlot.start_time))
    )
