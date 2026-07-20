from datetime import datetime, timedelta, timezone

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.db.models.pipeline_status import PipelineStage, PipelineStatus
from app.schemas.dashboard import DashboardStats


def _count_stage_since(db: Session, stage: PipelineStage, since: datetime) -> int:
    return db.scalar(
        select(func.count())
        .select_from(PipelineStatus)
        .where(PipelineStatus.status == stage, PipelineStatus.created_at >= since)
    ) or 0


def _pending_screening_count(db: Session) -> int:
    """Candidates whose most recent pipeline stage is PARSED or MATCHED, i.e.
    resumes that have been processed but not yet shortlisted or rejected."""
    latest_ts = (
        select(
            PipelineStatus.candidate_id,
            PipelineStatus.job_id,
            func.max(PipelineStatus.created_at).label("max_ts"),
        )
        .group_by(PipelineStatus.candidate_id, PipelineStatus.job_id)
        .subquery()
    )

    latest_status = select(PipelineStatus.status).join(
        latest_ts,
        and_(
            PipelineStatus.candidate_id == latest_ts.c.candidate_id,
            PipelineStatus.job_id == latest_ts.c.job_id,
            PipelineStatus.created_at == latest_ts.c.max_ts,
        ),
    )

    return db.scalar(
        select(func.count()).select_from(
            latest_status.where(PipelineStatus.status.in_([PipelineStage.PARSED, PipelineStage.MATCHED])).subquery()
        )
    ) or 0


def get_dashboard_stats(db: Session) -> DashboardStats:
    now = datetime.now(timezone.utc)
    start_of_today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    start_of_week = now - timedelta(days=7)

    return DashboardStats(
        applications_received_today=_count_stage_since(db, PipelineStage.APPLIED, start_of_today),
        resumes_downloaded_today=_count_stage_since(db, PipelineStage.RESUME_DOWNLOADED, start_of_today),
        pending_screening=_pending_screening_count(db),
        shortlisted_today=_count_stage_since(db, PipelineStage.SHORTLISTED, start_of_today),
        rejected_today=_count_stage_since(db, PipelineStage.REJECTED, start_of_today),
        # Proxies "scheduled today" rather than "slot date is today" until the
        # calendar-scheduling service (Layer 3) provides real InterviewSlot data.
        interviews_today=_count_stage_since(db, PipelineStage.INTERVIEW_SCHEDULED, start_of_today),
        offers_sent_today=_count_stage_since(db, PipelineStage.OFFER_SENT, start_of_today),
        joiners_this_week=_count_stage_since(db, PipelineStage.JOINED, start_of_week),
    )
