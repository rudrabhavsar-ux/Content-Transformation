import logging

from groq import Groq
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import get_settings

logger = logging.getLogger(__name__)

settings = get_settings()
client = Groq(api_key=settings.groq_api_key, timeout=settings.groq_timeout_seconds)


@retry(
    stop=stop_after_attempt(settings.groq_max_retries + 1),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    reraise=True,
)
def call_llm(system_prompt: str, user_content: str, max_tokens: int = 1500) -> str:
    """Single LLM call used by every agent. Keeping this in one place
    makes it easy to swap models, add retries, or add logging later.
    Retries on transient failures (timeouts, 5xx) up to GROQ_MAX_RETRIES times."""
    try:
        response = client.chat.completions.create(
            model=settings.groq_model,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
        )
        return response.choices[0].message.content
    except Exception:
        logger.exception("LLM call failed")
        raise
