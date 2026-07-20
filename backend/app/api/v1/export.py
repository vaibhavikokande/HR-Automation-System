import uuid

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.exceptions import NotFoundError
from app.db.models.job_description import JobDescription
from app.db.models.user import User, UserRole
from app.db.session import get_db
from app.services.excel_export import export_job_candidates_to_excel

router = APIRouter(prefix="/job-descriptions/{job_id}", tags=["export"])


@router.get("/export")
def export_candidates(
    job_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
) -> FileResponse:
    job = db.get(JobDescription, job_id)
    if job is None:
        raise NotFoundError("Job description not found")

    path = export_job_candidates_to_excel(db, job_id)
    filename = f"{job.title.replace(' ', '_')}_candidates.xlsx"
    return FileResponse(
        path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=filename,
    )
