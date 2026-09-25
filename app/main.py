from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.agents import check_compliance, classify, draft_output, extract_facts
from app.audit.audit import get_audit_entry, log_run, verify_chain
from app.core.config import get_settings
from app.core.logging_config import configure_logging
from app.schemas import TransformRequest, TransformResponse

configure_logging()
settings = get_settings()

app = FastAPI(title="GenAI content transformation platform — PS 26154 prototype")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_methods=["*"],
    allow_headers=["*"],
)


def require_api_key(x_api_key: str | None = Header(default=None)) -> None:
    """No-op if API_AUTH_KEY isn't set (handy for local dev demos);
    enforced once it's configured, e.g. before deploying for judging."""
    if settings.api_auth_key and x_api_key != settings.api_auth_key:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


@app.post("/transform", response_model=TransformResponse, dependencies=[Depends(require_api_key)])
def transform(request: TransformRequest) -> TransformResponse:
    # 1. Router: classify source type + target artefact
    classification = classify(request.source_content, request.output_request)
    source_type = request.source_type_hint or classification.get("source_type", "free_form_prompt")
    target_artefact = classification.get("target_artefact", "other")

    # 2. Extraction agent
    facts = extract_facts(request.source_content)

    # 3. Drafting agent, with a revise-on-fail loop
    draft = draft_output(facts, target_artefact)
    compliance = check_compliance(draft)

    revisions = 0
    while not compliance.get("passed", True) and revisions < settings.max_revisions:
        revision_note = f"\n\nRevision note from compliance review: {compliance.get('notes', '')}"
        draft = draft_output(facts + revision_note, target_artefact)
        compliance = check_compliance(draft)
        revisions += 1

    # 4. Audit log (hash-chained)
    audit = log_run(request.source_content, draft, source_type, target_artefact)

    return TransformResponse(
        source_type=source_type,
        target_artefact=target_artefact,
        extracted_facts=facts,
        draft=draft,
        compliance_notes=compliance.get("notes", ""),
        revisions=revisions,
        final_output=draft,
        audit_id=audit["audit_id"],
        audit_hash=audit["chain_hash"],
    )


@app.get("/audit/{audit_id}", dependencies=[Depends(require_api_key)])
def get_audit(audit_id: str) -> dict:
    entry = get_audit_entry(audit_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="Audit entry not found")
    return entry


@app.get("/audit/verify/chain", dependencies=[Depends(require_api_key)])
def verify_audit_chain() -> dict:
    """Recomputes the full hash chain and confirms nothing's been tampered with."""
    return verify_chain()


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "env": settings.env}
