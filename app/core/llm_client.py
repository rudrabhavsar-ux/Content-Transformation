import json
import logging
import re

from groq import BadRequestError, Groq
from tenacity import retry, stop_after_attempt, wait_exponential

from app.core.config import get_settings

logger = logging.getLogger(__name__)

settings = get_settings()
client = Groq(api_key=settings.groq_api_key, timeout=settings.groq_timeout_seconds)


def _chat_completion(system_prompt: str, user_content: str, max_tokens: int, json_mode: bool) -> str:
    kwargs = {}
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    response = client.chat.completions.create(
        model=settings.groq_model,
        max_tokens=max_tokens,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ],
        **kwargs,
    )
    return response.choices[0].message.content


def _is_json_validate_error(exc: BadRequestError) -> bool:
    body = exc.body
    if not isinstance(body, dict):
        return False
    return body.get("error", {}).get("code") == "json_validate_failed"


@retry(
    stop=stop_after_attempt(settings.groq_max_retries + 1),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    reraise=True,
)
def call_llm(
    system_prompt: str,
    user_content: str,
    max_tokens: int = 1500,
    json_mode: bool = False,
) -> str:
    """Single LLM call used by every agent. Keeping this in one place
    makes it easy to swap models, add retries, or add logging later.
    Retries on transient failures (timeouts, 5xx) up to GROQ_MAX_RETRIES times.

    json_mode=True asks Groq to constrain output to a valid JSON object
    (via response_format). This is normally more reliable than a bare
    "respond ONLY with JSON" instruction, but Groq's constrained decoding
    can itself fail outright on long/complex inputs — a 400 with
    code "json_validate_failed" instead of just returning malformed text.
    When that happens we fall back to an unconstrained call in the same
    attempt; parse_json_response() below handles the (possibly fenced or
    prose-wrapped) result from that fallback."""
    try:
        return _chat_completion(system_prompt, user_content, max_tokens, json_mode)
    except BadRequestError as exc:
        if json_mode and _is_json_validate_error(exc):
            logger.warning(
                "Groq JSON mode rejected the request (json_validate_failed); "
                "retrying this attempt without response_format."
            )
            return _chat_completion(system_prompt, user_content, max_tokens, json_mode=False)
        logger.exception("LLM call failed")
        raise
    except Exception:
        logger.exception("LLM call failed")
        raise


def parse_json_response(raw: str | None) -> dict | None:
    """Best-effort parsing of LLM output that's supposed to be a single JSON
    object. Even with json_mode=True this is worth keeping as a safety net.
    Returns None (rather than raising) if no JSON object could be recovered,
    so callers can decide how to fail (fall back / retry / fail closed)."""
    if not raw:
        return None
    text = raw.strip()

    # Strip a ```json ... ``` or ``` ... ``` fence if the model added one.
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
        text = re.sub(r"\n?```$", "", text).strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Last resort: grab the first {...} block in case of stray prose
    # before/after the JSON (e.g. "Sure, here's the JSON:\n{...}").
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass

    return None