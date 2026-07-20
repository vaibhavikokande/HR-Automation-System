import uuid

from fastapi import APIRouter, Depends, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.exceptions import NotFoundError
from app.db.models.job_description import JobDescription
from app.db.models.user import User, UserRole
from app.db.session import get_db
from app.schemas.job_description import JobDescriptionOut
from app.services.jd_parser import JDParser
from app.services.storage import get_storage
from app.services.text_extraction import extract_text

router = APIRouter(prefix="/job-descriptions", tags=["job-descriptions"])


@router.post("", response_model=JobDescriptionOut, status_code=201)
async def upload_job_description(
    file: UploadFile,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
) -> JobDescription:
    content = await file.read()
    raw_text, _ = extract_text(file.filename, content)

    extracted = JDParser().parse(raw_text)

    job = JobDescription(
        title=extracted.title,
        raw_text=raw_text,
        file_path="",  # set after we know the row id, below
        required_skills=extracted.required_skills,
        preferred_skills=extracted.preferred_skills,
        experience_min=extracted.experience_min,
        experience_max=extracted.experience_max,
        location=extracted.location,
        education=extracted.education,
        notice_period_days=extracted.notice_period_days,
        keywords=extracted.keywords,
        created_by=user.id,
    )
    db.add(job)
    db.flush()  # assigns job.id without committing

    job.file_path = get_storage().save_jd(job.title, job.id, file.filename, content)
    db.commit()
    db.refresh(job)
    return job


@router.get("", response_model=list[JobDescriptionOut])
def list_job_descriptions(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN, UserRole.INTERVIEWER)),
) -> list[JobDescription]:
    return list(db.scalars(select(JobDescription).order_by(JobDescription.created_at.desc())))


@router.get("/{job_id}", response_model=JobDescriptionOut)
def get_job_description(
    job_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN, UserRole.INTERVIEWER)),
) -> JobDescription:
    job = db.get(JobDescription, job_id)
    if job is None:
        raise NotFoundError("Job description not found")
    return job
