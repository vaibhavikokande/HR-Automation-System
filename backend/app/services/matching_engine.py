from dataclasses import dataclass

from app.core.config import get_settings
from app.db.models.match_score import PriorityLevel
from app.schemas.job_description import JobDescriptionExtracted
from app.schemas.resume import ResumeExtracted
from app.services.embeddings import EmbeddingService, get_embedding_service

_SKILL_MATCH_THRESHOLD = 0.55  # cosine similarity above this counts a skill as "covered"


@dataclass
class MatchResult:
    skill_match: float
    experience_match: float
    education_match: float
    location_match: float
    notice_match: float
    overall_score: float
    rationale: str
    priority: PriorityLevel


class MatchingEngine:
    """Computes a semantic, multi-dimensional match between a JD and a resume.

    Skill/education/location matching use sentence embeddings (cosine similarity)
    rather than exact keyword overlap, so paraphrases like "ReactJS" vs "React" or
    "Bangalore" vs "Bengaluru" are still recognized.
    """

    def __init__(self, embedding_service: EmbeddingService | None = None) -> None:
        self._embeddings = embedding_service or get_embedding_service()
        settings = get_settings()
        self._weights = {
            "skills": settings.WEIGHT_SKILLS,
            "experience": settings.WEIGHT_EXPERIENCE,
            "education": settings.WEIGHT_EDUCATION,
            "location": settings.WEIGHT_LOCATION,
            "notice": settings.WEIGHT_NOTICE,
        }

    def score(self, jd: JobDescriptionExtracted, resume: ResumeExtracted) -> MatchResult:
        skill_score, matched_required, missing_required = self._skill_match(jd, resume)
        experience_score, experience_note = self._experience_match(jd, resume)
        education_score = self._semantic_field_match(jd.education, resume.education)
        location_score = self._semantic_field_match(jd.location, resume.current_location)
        notice_score, notice_note = self._notice_match(jd, resume)

        overall = (
            skill_score * self._weights["skills"]
            + experience_score * self._weights["experience"]
            + education_score * self._weights["education"]
            + location_score * self._weights["location"]
            + notice_score * self._weights["notice"]
        )

        priority = self._classify_priority(overall, skill_score)
        rationale = self._build_rationale(
            overall, skill_score, matched_required, missing_required, experience_note, notice_note, priority
        )

        return MatchResult(
            skill_match=round(skill_score, 4),
            experience_match=round(experience_score, 4),
            education_match=round(education_score, 4),
            location_match=round(location_score, 4),
            notice_match=round(notice_score, 4),
            overall_score=round(overall, 4),
            rationale=rationale,
            priority=priority,
        )

    def _skill_match(
        self, jd: JobDescriptionExtracted, resume: ResumeExtracted
    ) -> tuple[float, list[str], list[str]]:
        if not jd.required_skills and not jd.preferred_skills:
            return 1.0, [], []
        if not resume.skills:
            return 0.0, [], list(jd.required_skills)

        required_score, matched_required, missing_required = self._coverage(jd.required_skills, resume.skills)
        preferred_score, _, _ = self._coverage(jd.preferred_skills, resume.skills)

        if jd.required_skills and jd.preferred_skills:
            combined = required_score * 0.8 + preferred_score * 0.2
        elif jd.required_skills:
            combined = required_score
        else:
            combined = preferred_score

        return combined, matched_required, missing_required

    def _coverage(self, jd_skills: list[str], candidate_skills: list[str]) -> tuple[float, list[str], list[str]]:
        if not jd_skills:
            return 1.0, [], []

        matched, missing = [], []
        similarities = []
        for jd_skill in jd_skills:
            best = max(self._embeddings.cosine_similarity(jd_skill, cand_skill) for cand_skill in candidate_skills)
            similarities.append(best)
            (matched if best >= _SKILL_MATCH_THRESHOLD else missing).append(jd_skill)

        return sum(similarities) / len(similarities), matched, missing

    def _experience_match(self, jd: JobDescriptionExtracted, resume: ResumeExtracted) -> tuple[float, str]:
        if jd.experience_min is None and jd.experience_max is None:
            return 1.0, "no experience requirement specified"
        if resume.total_experience_years is None:
            return 0.5, "candidate experience unknown"

        years = resume.total_experience_years
        lo = jd.experience_min if jd.experience_min is not None else 0
        hi = jd.experience_max if jd.experience_max is not None else lo + 100

        if lo <= years <= hi:
            return 1.0, f"{years} yrs is within the required {lo}-{hi} yrs range"
        gap = (lo - years) if years < lo else (years - hi)
        score = max(0.0, 1.0 - gap / max(lo, 1))
        return score, f"{years} yrs vs required {lo}-{hi} yrs ({gap:.1f} yrs off)"

    def _notice_match(self, jd: JobDescriptionExtracted, resume: ResumeExtracted) -> tuple[float, str]:
        if jd.notice_period_days is None:
            return 1.0, "no notice-period requirement specified"
        if resume.notice_period_days is None:
            return 0.5, "candidate notice period unknown"

        if resume.notice_period_days <= jd.notice_period_days:
            return 1.0, f"{resume.notice_period_days}d notice fits within {jd.notice_period_days}d requirement"

        overage = resume.notice_period_days - jd.notice_period_days
        score = max(0.0, 1.0 - overage / max(jd.notice_period_days, 1))
        return score, f"{resume.notice_period_days}d notice exceeds {jd.notice_period_days}d requirement by {overage}d"

    def _semantic_field_match(self, jd_value: str | None, resume_value: str | None) -> float:
        if not jd_value:
            return 1.0
        if not resume_value:
            return 0.0
        if jd_value.strip().lower() == resume_value.strip().lower():
            return 1.0
        return self._embeddings.cosine_similarity(jd_value, resume_value)

    @staticmethod
    def _classify_priority(overall: float, skill_score: float) -> PriorityLevel:
        if overall >= 0.8 and skill_score >= 0.7:
            return PriorityLevel.P1
        if overall >= 0.6:
            return PriorityLevel.P2
        return PriorityLevel.P3

    @staticmethod
    def _build_rationale(
        overall: float,
        skill_score: float,
        matched_required: list[str],
        missing_required: list[str],
        experience_note: str,
        notice_note: str,
        priority: PriorityLevel,
    ) -> str:
        parts = [f"Overall match {overall * 100:.0f}% (skills {skill_score * 100:.0f}%)."]
        if matched_required:
            parts.append(f"Matches required skills: {', '.join(matched_required)}.")
        if missing_required:
            parts.append(f"Missing/weak on: {', '.join(missing_required)}.")
        parts.append(experience_note.capitalize() + ".")
        parts.append(notice_note.capitalize() + ".")
        priority_note = {
            PriorityLevel.P1: "Strong all-round fit — recommend interviewing tomorrow.",
            PriorityLevel.P2: "Solid fit — recommend interviewing this week.",
            PriorityLevel.P3: "Partial fit — keep in pipeline for now.",
        }[priority]
        parts.append(priority_note)
        return " ".join(parts)
