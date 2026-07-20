import json

import anthropic
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.core.config import get_settings
from app.core.exceptions import ExternalServiceError
from app.core.logging import get_logger

logger = get_logger(__name__)

_RETRYABLE = (anthropic.APIConnectionError, anthropic.RateLimitError, anthropic.InternalServerError)


class LLMClient:
    """Thin wrapper around the Claude API used for JD/resume structuring.

    Centralized here so retry policy, model selection, and error handling for
    every LLM call live in one place instead of being duplicated per caller.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self._model = settings.LLM_MODEL
        self._client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY) if settings.ANTHROPIC_API_KEY else None

    @retry(
        retry=retry_if_exception_type(_RETRYABLE),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True,
    )
    def extract_json(self, system_prompt: str, user_content: str, max_tokens: int = 2048) -> dict:
        """Send a structuring prompt to Claude and parse the JSON response."""
        if self._client is None:
            raise ExternalServiceError("ANTHROPIC_API_KEY is not configured")

        try:
            response = self._client.messages.create(
                model=self._model,
                max_tokens=max_tokens,
                system=system_prompt,
                messages=[{"role": "user", "content": user_content}],
            )
        except _RETRYABLE:
            raise
        except anthropic.APIError as exc:
            logger.error("llm_call_failed", error=str(exc))
            raise ExternalServiceError("LLM structuring call failed") from exc

        text = "".join(block.text for block in response.content if block.type == "text")
        return _parse_json_block(text)


def _parse_json_block(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end != -1:
            return json.loads(text[start : end + 1])
        raise ExternalServiceError("LLM returned non-JSON output") from exc


_llm_client: LLMClient | None = None


def get_llm_client() -> LLMClient:
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient()
    return _llm_client
