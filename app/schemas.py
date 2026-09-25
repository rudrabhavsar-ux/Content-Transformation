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
    revisions: int
    final_output: str
    audit_id: str
    audit_hash: str
