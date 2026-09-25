import json
import logging

from app.core.llm_client import call_llm

logger = logging.getLogger(__name__)

COMPLIANCE_SYSTEM_PROMPT = """You are the compliance and style reviewer. Check the draft below for:
- factual claims that are not traceable to the source facts
- tone mismatches for the target artefact type
- any overly sensitive detail that should not appear in a public-facing document

Respond ONLY with valid JSON in this exact shape, no other text:
{"passed": true or false, "notes": "short explanation"}"""


def check_compliance(draft: str) -> dict:
    raw = call_llm(COMPLIANCE_SYSTEM_PROMPT, draft, max_tokens=300)
    cleaned = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        logger.warning("Compliance agent returned non-JSON output: %r", raw)
        return {
            "passed": False,
            "notes": "Compliance check response could not be parsed — flagged for manual review rather than auto-passed.",
        }