from app.core.llm_client import call_llm

DRAFTING_SYSTEM_PROMPT_TEMPLATE = """You are the drafting agent. Write a {target_artefact} using
ONLY the facts provided below. Match the tone, structure, and length conventions expected for a
{target_artefact}. Do not invent facts that are not present in the input."""


def draft_output(facts: str, target_artefact: str) -> str:
    system_prompt = DRAFTING_SYSTEM_PROMPT_TEMPLATE.format(target_artefact=target_artefact)
    return call_llm(system_prompt, facts, max_tokens=1200)
