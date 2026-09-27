from typing import Optional

from pydantic import BaseModel


class TransformRequest(BaseModel):
    source_content: str
    output_request: str  # free-form description of the desired artefact
    source_type_hint: Optional[str] = None  # optional operator override


class TransformResponse(BaseModel):
    source_type: str
    target_artefact: str
    extracted_facts: str
    draft: str
    compliance_notes: str
    compliance_passed: bool
    revisions: int
    final_output: str
    audit_id: str
    audit_hash: str


class PdfExportRequest(BaseModel):
    """Body for POST /export/pdf. `content` is normally a TransformResponse's
    final_output; the rest are optional metadata shown on the report."""

    content: str
    title: str = "Generated artefact"
    source_type: Optional[str] = None
    target_artefact: Optional[str] = None
    revisions: Optional[int] = None
    compliance_notes: Optional[str] = None
    audit_id: Optional[str] = None
    audit_hash: Optional[str] = None
