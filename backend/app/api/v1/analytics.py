import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.models.user import User, UserRole
from app.db.session import get_db
from app.schemas.analytics import AnalyticsOverview
from app.services.analytics import get_analytics_overview

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("", response_model=AnalyticsOverview)
def get_analytics(
    job_id: uuid.UUID | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN, UserRole.INTERVIEWER)),
) -> AnalyticsOverview:
    return get_analytics_overview(db, job_id)
