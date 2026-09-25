import logging

from app.core.llm_client import call_llm, parse_json_response

logger = logging.getLogger(__name__)

ROUTER_SYSTEM_PROMPT = """You are the routing agent for a GenAI content transformation platform.
Given a piece of source content and a description of the desired output, classify both:

1. source_type: one of [news_article, report, advisory, threat_intel, policy_document,
   research_paper, incident_report, free_form_prompt]
2. target_artefact: one of [press_release, executive_summary, public_advisory,
   social_media_post, briefing_note, faq, sitrep_alert, translated_version, other]

Respond ONLY with valid JSON in this exact shape, no other text:
{"source_type": "...", "target_artefact": "..."}"""


ROUTER_CONTENT_CHAR_LIMIT = 6000  # classification only needs a representative sample, not the whole document


def classify(source_content: str, output_request: str) -> dict:
    sample = source_content[:ROUTER_CONTENT_CHAR_LIMIT]
    if len(source_content) > ROUTER_CONTENT_CHAR_LIMIT:
        sample += "\n...[truncated for classification]"
    user_content = f"SOURCE CONTENT:\n{sample}\n\nDESIRED OUTPUT:\n{output_request}"
    raw = call_llm(ROUTER_SYSTEM_PROMPT, user_content, max_tokens=300, json_mode=True)
    parsed = parse_json_response(raw)

    if parsed is not None and "source_type" in parsed and "target_artefact" in parsed:
        return parsed

    logger.warning("Router returned unparseable output, falling back to defaults: %r", raw)
    # Safe fallback so a malformed classification never crashes the pipeline
    return {"source_type": "free_form_prompt", "target_artefact": "other"}