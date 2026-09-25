"""Turn a transform result into a polished PDF report.

Pure-Python rendering (markdown -> HTML -> PDF via xhtml2pdf) so there's no
external binary (wkhtmltopdf, GTK, etc.) to install on the demo machine.
"""

from __future__ import annotations

import io
from datetime import datetime, timezone

import markdown as md
from xhtml2pdf import pisa

_CSS = """
<style>
    @page {
        size: A4;
        margin: 2.2cm 1.8cm 2.4cm 1.8cm;
        @frame footer_frame {
            -pdf-frame-content: footer_content;
            bottom: 1cm;
            margin-left: 1.8cm;
            margin-right: 1.8cm;
            height: 1cm;
        }
    }
    body { font-family: Helvetica, Arial, sans-serif; font-size: 10.5pt; color: #1a1a1a; line-height: 1.5; }
    h1.doc-title { font-size: 20pt; color: #0f2c4c; margin-bottom: 2pt; }
    p.doc-subtitle { font-size: 10pt; color: #667085; margin-top: 0pt; margin-bottom: 14pt; }
    table.meta { width: 100%; border-collapse: collapse; margin-bottom: 16pt; }
    table.meta td { border: 0.5pt solid #d0d5dd; padding: 5pt 8pt; font-size: 8.5pt; }
    table.meta td.label { background-color: #f2f4f7; color: #475467; width: 28%; font-weight: bold; }
    h2.section { font-size: 12pt; color: #0f2c4c; border-bottom: 0.75pt solid #d0d5dd;
                 padding-bottom: 3pt; margin-top: 18pt; margin-bottom: 8pt; }
    .content h1 { font-size: 15pt; color: #0f2c4c; margin-top: 12pt; }
    .content h2 { font-size: 13pt; color: #0f2c4c; margin-top: 10pt; }
    .content h3 { font-size: 11.5pt; color: #101828; margin-top: 8pt; }
    .content p { margin: 6pt 0; }
    .content li { margin: 3pt 0; }
    .compliance-box { background-color: #f9fafb; border: 0.5pt solid #d0d5dd; border-left: 3pt solid #0f8a5f;
                       padding: 8pt 10pt; font-size: 9pt; color: #344054; }
    #footer_content { font-size: 7.5pt; color: #98a2b3; text-align: center;
                       border-top: 0.5pt solid #eaecf0; padding-top: 4pt; }
</style>
"""


# xhtml2pdf's default core font (Helvetica) only covers WinAnsi/cp1252. LLM output routinely
# includes punctuation outside that set — most commonly a non-breaking hyphen (U+2011) in compound
# words like "denial‑of‑service", used to stop them wrapping mid-word — which otherwise renders as
# a "missing glyph" box (■). Normalize the common offenders to plain ASCII before rendering.
_UNICODE_PUNCTUATION_FIXES = {
    "\u2010": "-",  # hyphen
    "\u2011": "-",  # non-breaking hyphen — the usual culprit
    "\u2012": "-",  # figure dash
    "\u2212": "-",  # minus sign
    "\u00a0": " ",  # non-breaking space
    "\u200b": "",  # zero-width space
    "\ufeff": "",  # BOM / zero-width no-break space
}


def _normalize_text(text: str) -> str:
    if not text:
        return text
    for bad, good in _UNICODE_PUNCTUATION_FIXES.items():
        text = text.replace(bad, good)
    return text


def _row(label: str, value: str) -> str:
    return f'<tr><td class="label">{label}</td><td>{value}</td></tr>'


def build_pdf_bytes(
    *,
    title: str,
    content_markdown: str,
    source_type: str = "",
    target_artefact: str = "",
    revisions: int | None = None,
    compliance_notes: str = "",
    audit_id: str = "",
    audit_hash: str = "",
) -> bytes:
    """Render a transform result as a PDF report and return the raw bytes."""
    title = _normalize_text(title)
    content_markdown = _normalize_text(content_markdown)
    compliance_notes = _normalize_text(compliance_notes)

    content_html = md.markdown(content_markdown or "", extensions=["extra", "sane_lists"])
    compliance_html = (
        md.markdown(compliance_notes, extensions=["extra"])
        if compliance_notes
        else "<p><em>No notes returned.</em></p>"
    )
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    meta_rows = "".join(
        [
            _row("Source type", source_type or "—"),
            _row("Target artefact", (target_artefact or "—").replace("_", " ")),
            _row("Revisions", str(revisions) if revisions is not None else "—"),
            _row("Audit ID", audit_id or "—"),
            _row("Audit hash", audit_hash or "—"),
            _row("Generated", generated_at),
        ]
    )

    html = f"""
    <html>
    <head>{_CSS}</head>
    <body>
        <h1 class="doc-title">{title}</h1>
        <p class="doc-subtitle">GenAI content transformation platform &mdash; PS 26154</p>

        <table class="meta">{meta_rows}</table>

        <h2 class="section">Compliance review</h2>
        <div class="compliance-box">{compliance_html}</div>

        <h2 class="section">Final output</h2>
        <div class="content">{content_html}</div>

        <div id="footer_content">
            Tamper-evident audit record &mdash; ID {audit_id or "n/a"} &middot; hash {audit_hash or "n/a"}
        </div>
    </body>
    </html>
    """

    buffer = io.BytesIO()
    result = pisa.CreatePDF(src=html, dest=buffer)
    if result.err:
        raise RuntimeError(f"PDF generation failed with {result.err} error(s)")
    return buffer.getvalue()
