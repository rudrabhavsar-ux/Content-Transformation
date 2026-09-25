from app.core.llm_client import call_llm

EXTRACTION_SYSTEM_PROMPT = """You are the extraction agent. Pull out key facts, entities, dates,
and (if present) technical indicators such as CVEs, IOCs, or affected systems from the source
content. Output a clean bulleted list of facts only. Do not add commentary or opinions, and do
not invent facts that are not present in the source."""


def extract_facts(source_content: str) -> str:
    return call_llm(EXTRACTION_SYSTEM_PROMPT, source_content, max_tokens=800)
