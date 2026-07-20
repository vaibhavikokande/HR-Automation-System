from app.schemas.job_description import JobDescriptionExtracted
from app.services.llm_client import LLMClient, get_llm_client

_SYSTEM_PROMPT = """You are an expert technical recruiter. Extract structured fields from the \
job description text the user provides. Respond with ONLY a JSON object matching this shape, \
no prose, no markdown fences:

{
  "title": string,
  "required_skills": string[],
  "preferred_skills": string[],
  "experience_min": number | null,   // years
  "experience_max": number | null,   // years
  "location": string | null,
  "education": string | null,
  "notice_period_days": number | null,
  "keywords": string[]               // searchable keywords for candidate sourcing
}

Rules:
- required_skills are must-haves explicitly stated as mandatory; preferred_skills are nice-to-haves.
- Normalize skill names (e.g. "ReactJS" -> "React").
- If a field is not mentioned, use null (or an empty array for list fields).
- keywords should be a deduplicated list combining title, top skills, and seniority terms, \
suitable for a candidate search query."""


class JDParser:
    def __init__(self, llm_client: LLMClient | None = None) -> None:
        self._llm = llm_client or get_llm_client()

    def parse(self, raw_text: str) -> JobDescriptionExtracted:
        data = self._llm.extract_json(_SYSTEM_PROMPT, raw_text)
        return JobDescriptionExtracted.model_validate(data)
