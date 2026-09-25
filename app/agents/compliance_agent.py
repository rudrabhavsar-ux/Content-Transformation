import logging
import re

from app.core.llm_client import call_llm, parse_json_response

logger = logging.getLogger(__name__)

COMPLIANCE_SYSTEM_PROMPT = """You are the compliance and style reviewer. Check the draft below for:
- factual claims that are not traceable to the source facts
- tone mismatches for the target artefact type
- any overly sensitive detail that should not appear in a public-facing document

Keep "notes" to one short sentence. Respond ONLY with valid JSON in this exact shape, no other text:
{"passed": true or false, "notes": "short explanation"}"""

# A longer draft (e.g. a full press release) going into the review makes Groq's JSON reply more
# prone to truncation or a stray unescaped quote inside "notes" — bumped up from 300 to give the
# model enough room to actually close the JSON object.
_MAX_TOKENS = 500

_PASSED_RE = re.compile(r'"passed"\s*:\s*(true|false)', re.IGNORECASE)
_NOTES_RE = re.compile(r'"notes"\s*:\s*"((?:[^"\\]|\\.)*)"', re.DOTALL)


def _regex_fallback(raw: str) -> dict | None:
    """Last-resort extraction of {passed, notes} when the JSON itself is malformed
    (truncated mid-string, an unescaped quote in notes, stray trailing text) but the
    fields are still visibly present in the raw text — recovers a real verdict instead
    of failing the draft closed just because the JSON didn't parse cleanly."""
    if not raw:
        return None
    passed_match = _PASSED_RE.search(raw)
    if not passed_match:
        return None
    notes_match = _NOTES_RE.search(raw)
    notes = notes_match.group(1).replace('\\"', '"') if notes_match else "(notes truncated)"
    return {"passed": passed_match.group(1).lower() == "true", "notes": notes}


def check_compliance(draft: str) -> dict:
    raw = call_llm(COMPLIANCE_SYSTEM_PROMPT, draft, max_tokens=_MAX_TOKENS, json_mode=True)
    parsed = parse_json_response(raw)

    if parsed is not None and "passed" in parsed:
        return parsed

    fallback = _regex_fallback(raw or "")
    if fallback is not None:
        logger.warning("Compliance agent JSON was malformed; recovered via regex fallback: %r", raw)
        return fallback

    logger.warning("Compliance agent returned unparseable output, failing closed: %r", raw)
    return {
        "passed": False,
        "notes": "Compliance check response could not be parsed — flagged for manual review rather than auto-passed.",
    }
