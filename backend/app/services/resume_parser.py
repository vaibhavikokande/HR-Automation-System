from app.schemas.resume import ResumeExtracted
from app.services.llm_client import LLMClient, get_llm_client

_SYSTEM_PROMPT = """You are an expert technical recruiter. Extract structured fields from the \
resume text the user provides. Respond with ONLY a JSON object matching this shape, no prose, \
no markdown fences:

{
  "name": string | null,
  "email": string | null,
  "phone": string | null,
  "total_experience_years": number | null,
  "skills": string[],
  "education": string | null,
  "projects": string[],
  "certifications": string[],
  "current_company": string | null,
  "current_location": string | null,
  "expected_salary": number | null,
  "notice_period_days": number | null
}

Rules:
- Normalize skill names the same way a technical recruiter would (e.g. "ReactJS" -> "React").
- total_experience_years should be your best estimate in years from the work history, one decimal place.
- If a field is not present in the resume, use null (or an empty array for list fields).
- Never invent information that is not in the text."""


class ResumeParser:
    def __init__(self, llm_client: LLMClient | None = None) -> None:
        self._llm = llm_client or get_llm_client()

    def parse(self, resume_text: str) -> ResumeExtracted:
        data = self._llm.extract_json(_SYSTEM_PROMPT, resume_text)
        return ResumeExtracted.model_validate(data)
