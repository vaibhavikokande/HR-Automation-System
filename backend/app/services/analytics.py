import uuid
from collections import Counter
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models.candidate import Candidate
from app.db.models.match_score import MatchScore
from app.db.models.pipeline_status import PipelineStage, PipelineStatus
from app.db.models.resume import Resume
from app.db.models.user import User
from app.schemas.analytics import AnalyticsOverview, LabeledCount, RecruiterProductivity, TimeToHireStats

_EXPERIENCE_BUCKETS = [(0, 2), (2, 5), (5, 8), (8, 12), (12, None)]
_SCORE_BUCKETS = [(0, 20), (20, 40), (40, 60), (60, 80), (80, 101)]
_PRODUCTIVITY_WINDOW_DAYS = 30
_TOP_SKILLS_LIMIT = 15


def _skills_distribution(db: Session, job_id: uuid.UUID | None) -> list[LabeledCount]:
    query = select(Resume.parsed_json)
    if job_id:
        query = query.where(Resume.job_id == job_id)

    counter: Counter[str] = Counter()
    for (parsed,) in db.execute(query).all():
        counter.update((parsed or {}).get("skills") or [])

    return [LabeledCount(label=skill, count=count) for skill, count in counter.most_common(_TOP_SKILLS_LIMIT)]


def _location_distribution(db: Session, job_id: uuid.UUID | None) -> list[LabeledCount]:
    query = select(Candidate.current_location, func.count(func.distinct(Candidate.id)))
    if job_id:
        query = query.join(Resume, Resume.candidate_id == Candidate.id).where(Resume.job_id == job_id)
    query = query.group_by(Candidate.current_location)

    rows = db.execute(query).all()
    return sorted(
        (LabeledCount(label=location or "Unknown", count=count) for location, count in rows),
        key=lambda item: item.count,
        reverse=True,
    )


def _bucket_label(lo: float, hi: float | None, suffix: str) -> str:
    return f"{lo}-{hi}{suffix}" if hi is not None else f"{lo}+{suffix}"


def _experience_distribution(db: Session, job_id: uuid.UUID | None) -> list[LabeledCount]:
    query = select(Candidate.total_experience_years)
    if job_id:
        query = query.join(Resume, Resume.candidate_id == Candidate.id).where(Resume.job_id == job_id)

    values = [row[0] for row in db.execute(query).all()]
    buckets = {_bucket_label(lo, hi, " yrs"): 0 for lo, hi in _EXPERIENCE_BUCKETS}
    buckets["Unknown"] = 0

    for years in values:
        if years is None:
            buckets["Unknown"] += 1
            continue
        for lo, hi in _EXPERIENCE_BUCKETS:
            if years >= lo and (hi is None or years < hi):
                buckets[_bucket_label(lo, hi, " yrs")] += 1
                break

    return [LabeledCount(label=label, count=count) for label, count in buckets.items()]


def _match_score_histogram(db: Session, job_id: uuid.UUID | None) -> list[LabeledCount]:
    query = select(MatchScore.overall_score)
    if job_id:
        query = query.where(MatchScore.job_id == job_id)

    percentages = [row[0] * 100 for row in db.execute(query).all()]
    buckets = {f"{lo}-{min(hi, 100)}%": 0 for lo, hi in _SCORE_BUCKETS}

    for pct in percentages:
        for lo, hi in _SCORE_BUCKETS:
            if lo <= pct < hi:
                buckets[f"{lo}-{min(hi, 100)}%"] += 1
                break

    return [LabeledCount(label=label, count=count) for label, count in buckets.items()]


def _time_to_hire(db: Session, job_id: uuid.UUID | None) -> TimeToHireStats:
    query = select(PipelineStatus.candidate_id, PipelineStatus.job_id, PipelineStatus.status, PipelineStatus.created_at)
    if job_id:
        query = query.where(PipelineStatus.job_id == job_id)

    applied_at: dict[tuple, datetime] = {}
    joined_at: dict[tuple, datetime] = {}
    for candidate_id, cand_job_id, status, created_at in db.execute(query).all():
        key = (candidate_id, cand_job_id)
        if status == PipelineStage.APPLIED:
            applied_at[key] = min(created_at, applied_at.get(key, created_at))
        elif status == PipelineStage.JOINED:
            joined_at[key] = min(created_at, joined_at.get(key, created_at))

    deltas_days = [
        (joined_at[key] - applied_at[key]).total_seconds() / 86400
        for key in joined_at
        if key in applied_at
    ]

    if not deltas_days:
        return TimeToHireStats(average_days=None, sample_size=0)
    return TimeToHireStats(average_days=round(sum(deltas_days) / len(deltas_days), 1), sample_size=len(deltas_days))


def _recruiter_productivity(db: Session, job_id: uuid.UUID | None) -> list[RecruiterProductivity]:
    since = datetime.now(timezone.utc) - timedelta(days=_PRODUCTIVITY_WINDOW_DAYS)
    query = select(PipelineStatus.updated_by, func.count()).where(PipelineStatus.created_at >= since)
    if job_id:
        query = query.where(PipelineStatus.job_id == job_id)
    query = query.group_by(PipelineStatus.updated_by)

    rows = db.execute(query).all()
    if not rows:
        return []

    users = {u.id: u.full_name for u in db.scalars(select(User).where(User.id.in_([r[0] for r in rows])))}
    productivity = [
        RecruiterProductivity(recruiter_name=users.get(recruiter_id, "Unknown"), actions=count)
        for recruiter_id, count in rows
    ]
    return sorted(productivity, key=lambda item: item.actions, reverse=True)


def get_analytics_overview(db: Session, job_id: uuid.UUID | None = None) -> AnalyticsOverview:
    return AnalyticsOverview(
        skills_distribution=_skills_distribution(db, job_id),
        location_distribution=_location_distribution(db, job_id),
        experience_distribution=_experience_distribution(db, job_id),
        match_score_histogram=_match_score_histogram(db, job_id),
        time_to_hire=_time_to_hire(db, job_id),
        recruiter_productivity=_recruiter_productivity(db, job_id),
    )
