import io

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pypdf import PdfReader

from app.agents import check_compliance, classify, draft_output, extract_facts
from app.audit.audit import get_audit_entry, log_run, verify_chain
from app.core.config import get_settings
from app.core.logging_config import configure_logging
from app.core.pdf_export import build_pdf_bytes
from app.schemas import PdfExportRequest, TransformRequest, TransformResponse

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


def _run_pipeline(source_content: str, output_request: str, source_type_hint: str | None) -> TransformResponse:
    """Router -> extraction -> drafting -> compliance (with revise-on-fail loop) -> audit log.
    Shared by /transform and /transform/pdf so a PDF upload goes through exactly
    the same pipeline as pasted text — only how source_content is obtained differs."""
    # 1. Router: classify source type + target artefact
    classification = classify(source_content, output_request)
    source_type = source_type_hint or classification.get("source_type", "free_form_prompt")
    target_artefact = classification.get("target_artefact", "other")

    # 2. Extraction agent
    facts = extract_facts(source_content)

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
    audit = log_run(source_content, draft, source_type, target_artefact)

    return TransformResponse(
        source_type=source_type,
        target_artefact=target_artefact,
        extracted_facts=facts,
        draft=draft,
        compliance_notes=compliance.get("notes", ""),
        compliance_passed=compliance.get("passed", True),
        revisions=revisions,
        final_output=draft,
        audit_id=audit["audit_id"],
        audit_hash=audit["chain_hash"],
    )


@app.post("/transform", response_model=TransformResponse, dependencies=[Depends(require_api_key)])
def transform(request: TransformRequest) -> TransformResponse:
    return _run_pipeline(request.source_content, request.output_request, request.source_type_hint)


MIN_PDF_TEXT_CHARS = 200  # below this, extraction almost certainly failed (scanned/image-only PDF)


@app.post("/transform/pdf", response_model=TransformResponse, dependencies=[Depends(require_api_key)])
def transform_pdf(
    file: UploadFile = File(...),
    output_request: str = Form(...),
    source_type_hint: str | None = Form(default=None),
) -> TransformResponse:
    """Same pipeline as /transform, but the source content comes from an
    uploaded PDF's extracted text instead of a pasted string."""
    is_pdf = (file.content_type in ("application/pdf", "application/x-pdf")) or (
        file.filename or ""
    ).lower().endswith(".pdf")
    if not is_pdf:
        raise HTTPException(status_code=400, detail="Only PDF files are supported on this endpoint")

    try:
        reader = PdfReader(io.BytesIO(file.file.read()))
        source_content = "\n".join((page.extract_text() or "") for page in reader.pages).strip()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not read PDF: {exc}") from exc

    if len(source_content) < MIN_PDF_TEXT_CHARS:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Only {len(source_content)} character(s) of text could be extracted from this PDF "
                f"(need at least {MIN_PDF_TEXT_CHARS}). This usually means it's a scanned/photographed "
                "PDF or is mostly diagrams/tables — plain text extraction can't read image content, "
                "and this prototype doesn't run OCR yet. Try a digitally-typed PDF, or paste the text "
                "content directly instead."
            ),
        )

    return _run_pipeline(source_content, output_request, source_type_hint)


@app.post("/export/pdf", dependencies=[Depends(require_api_key)])
def export_pdf(request: PdfExportRequest) -> Response:
    """Render any transform result (or arbitrary markdown) as a downloadable PDF report."""
    try:
        pdf_bytes = build_pdf_bytes(
            title=request.title,
            content_markdown=request.content,
            source_type=request.source_type or "",
            target_artefact=request.target_artefact or "",
            revisions=request.revisions,
            compliance_notes=request.compliance_notes or "",
            audit_id=request.audit_id or "",
            audit_hash=request.audit_hash or "",
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Could not generate PDF: {exc}") from exc

    filename = f"{(request.target_artefact or 'output').replace(' ', '_')}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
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