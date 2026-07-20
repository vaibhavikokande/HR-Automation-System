import uuid

from fastapi import APIRouter, Depends, Form, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.exceptions import NotFoundError
from app.core.logging import get_logger
from app.db.models.candidate import Candidate
from app.db.models.job_description import JobDescription
from app.db.models.match_score import MatchScore, PriorityLevel
from app.db.models.pipeline_status import PipelineStage, PipelineStatus
from app.db.models.resume import Resume
from app.db.models.search_history import SearchHistory
from app.db.models.user import User, UserRole
from app.db.session import get_db
from app.schemas.job_description import JobDescriptionExtracted
from app.schemas.match_score import MatchScoreOut
from app.schemas.search_history import SearchHistoryOut
from app.services.embeddings import get_embedding_service
from app.services.matching_engine import MatchingEngine
from app.services.resume_parser import ResumeParser
from app.services.storage import get_storage
from app.services.text_extraction import extract_text

router = APIRouter(prefix="/job-descriptions/{job_id}", tags=["resumes"])
logger = get_logger(__name__)


def _record_stage(db: Session, candidate_id: uuid.UUID, job_id: uuid.UUID, stage: PipelineStage, user_id: uuid.UUID) -> None:
    db.add(PipelineStatus(candidate_id=candidate_id, job_id=job_id, status=stage, updated_by=user_id))


@router.post("/resumes", response_model=list[MatchScoreOut], status_code=201)
async def import_resumes(
    job_id: uuid.UUID,
    files: list[UploadFile],
    query: str | None = Form(None),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
) -> list[MatchScoreOut]:
    job = db.get(JobDescription, job_id)
    if job is None:
        raise NotFoundError("Job description not found")

    jd_extracted = JobDescriptionExtracted(
        title=job.title,
        required_skills=job.required_skills,
        preferred_skills=job.preferred_skills,
        experience_min=job.experience_min,
        experience_max=job.experience_max,
        location=job.location,
        education=job.education,
        notice_period_days=job.notice_period_days,
        keywords=job.keywords,
    )

    storage = get_storage()
    parser = ResumeParser()
    engine = MatchingEngine()
    embeddings = get_embedding_service()

    start_index = len(list(db.scalars(select(Resume.id).where(Resume.job_id == job_id))))

    results: list[tuple[MatchScore, str, uuid.UUID]] = []
    for offset, upload in enumerate(files, start=1):
        content = await upload.read()
        try:
            resume_text, ocr_used = extract_text(upload.filename, content)
            extracted = parser.parse(resume_text)
        except Exception as exc:  # noqa: BLE001 - one bad resume must not abort the batch
            logger.warning("resume_parse_failed", filename=upload.filename, error=str(exc))
            continue

        candidate = None
        if extracted.email:
            candidate = db.scalar(select(Candidate).where(Candidate.email == extracted.email))
        if candidate is None:
            candidate = Candidate(
                name=extracted.name or upload.filename,
                email=extracted.email,
                phone=extracted.phone,
                current_company=extracted.current_company,
                current_location=extracted.current_location,
                expected_salary=extracted.expected_salary,
                notice_period_days=extracted.notice_period_days,
                total_experience_years=extracted.total_experience_years,
            )
            db.add(candidate)
            db.flush()

        file_path = storage.save_resume(job.title, job.id, start_index + offset, upload.filename, content)
        resume = Resume(
            candidate_id=candidate.id,
            job_id=job.id,
            file_path=file_path,
            parsed_json=extracted.model_dump(),
            ocr_used=ocr_used,
        )
        db.add(resume)
        db.flush()

        _record_stage(db, candidate.id, job.id, PipelineStage.APPLIED, user.id)
        _record_stage(db, candidate.id, job.id, PipelineStage.RESUME_DOWNLOADED, user.id)
        _record_stage(db, candidate.id, job.id, PipelineStage.PARSED, user.id)

        embeddings.upsert_resume_embedding(job.id, resume.id, candidate.id, resume_text)

        match = engine.score(jd_extracted, extracted)
        match_score = MatchScore(
            resume_id=resume.id,
            job_id=job.id,
            skill_match=match.skill_match,
            experience_match=match.experience_match,
            education_match=match.education_match,
            location_match=match.location_match,
            notice_match=match.notice_match,
            overall_score=match.overall_score,
            rationale=match.rationale,
            priority=match.priority,
        )
        db.add(match_score)
        _record_stage(db, candidate.id, job.id, PipelineStage.MATCHED, user.id)
        results.append((match_score, candidate.name, candidate.id))

    # No explicit shortlist/reject action exists yet (Layer 2), so this snapshot
    # uses the auto-classified priority as a proxy: P1/P2 count as shortlisted,
    # P3 as not-yet-viable, matching what the matching engine already recommends.
    shortlisted = sum(1 for m, _, _ in results if m.priority in (PriorityLevel.P1, PriorityLevel.P2))
    rejected = sum(1 for m, _, _ in results if m.priority == PriorityLevel.P3)
    db.add(
        SearchHistory(
            job_id=job.id,
            query=query or ", ".join(job.keywords) or job.title,
            run_by=user.id,
            candidates_downloaded=len(results),
            shortlisted=shortlisted,
            rejected=rejected,
        )
    )

    db.commit()
    for m, _, _ in results:
        db.refresh(m)

    ranked = sorted(results, key=lambda triple: triple[0].overall_score, reverse=True)
    return [
        MatchScoreOut(
            id=m.id,
            resume_id=m.resume_id,
            job_id=m.job_id,
            candidate_id=candidate_id,
            candidate_name=name,
            skill_match=m.skill_match,
            experience_match=m.experience_match,
            education_match=m.education_match,
            location_match=m.location_match,
            notice_match=m.notice_match,
            overall_score=m.overall_score,
            rationale=m.rationale,
            priority=m.priority,
        )
        for m, name, candidate_id in ranked
    ]


@router.get("/candidates", response_model=list[MatchScoreOut])
def list_ranked_candidates(
    job_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN, UserRole.INTERVIEWER)),
) -> list[dict]:
    rows = db.execute(
        select(MatchScore, Candidate.name, Candidate.id)
        .join(Resume, Resume.id == MatchScore.resume_id)
        .join(Candidate, Candidate.id == Resume.candidate_id)
        .where(MatchScore.job_id == job_id)
        .order_by(MatchScore.overall_score.desc())
    ).all()

    return [
        MatchScoreOut(
            id=score.id,
            resume_id=score.resume_id,
            job_id=score.job_id,
            candidate_id=candidate_id,
            candidate_name=name,
            skill_match=score.skill_match,
            experience_match=score.experience_match,
            education_match=score.education_match,
            location_match=score.location_match,
            notice_match=score.notice_match,
            overall_score=score.overall_score,
            rationale=score.rationale,
            priority=score.priority,
        )
        for score, name, candidate_id in rows
    ]


@router.get("/search-history", response_model=list[SearchHistoryOut])
def list_search_history(
    job_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.HR, UserRole.ADMIN)),
) -> list[SearchHistory]:
    return list(
        db.scalars(select(SearchHistory).where(SearchHistory.job_id == job_id).order_by(SearchHistory.run_at.desc()))
    )
