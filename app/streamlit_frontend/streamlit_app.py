import re
import time

import requests
import streamlit as st

# ---------------------------------------------------------------------------
# Document minimap helpers — a scaled-down overview of the final output,
# similar to a code editor's minimap: a proportional shape of the doc plus
# a clickable heading outline, both jumping to the matching section.
# ---------------------------------------------------------------------------

_HEADING_RE = re.compile(r"^(#{1,4})\s+(.*)$", re.MULTILINE)
_PALETTE = ["#0f2c4c", "#2e6f9e", "#5b9bd5", "#9dc3e6", "#c9e0f4"]


def _slugify(text: str, seen: dict) -> str:
    slug = re.sub(r"[^a-z0-9\s-]", "", text.lower())
    slug = re.sub(r"[\s-]+", "-", slug).strip("-") or "section"
    count = seen.get(slug, 0)
    seen[slug] = count + 1
    return f"{slug}-{count}" if count else slug


def add_heading_anchors(markdown_text: str) -> str:
    """Insert an HTML anchor above each heading so outline links can jump to it."""
    seen: dict = {}
    out_lines = []
    for line in markdown_text.splitlines():
        match = re.match(r"^(#{1,4})\s+(.*)$", line.strip())
        if match:
            out_lines.append(f'<a name="{_slugify(match.group(2).strip(), seen)}"></a>')
        out_lines.append(line)
    return "\n".join(out_lines)


def build_outline(markdown_text: str) -> list[tuple[int, str, str]]:
    """(heading level, heading text, anchor slug) for every heading, in order."""
    seen: dict = {}
    return [
        (len(m.group(1)), m.group(2).strip(), _slugify(m.group(2).strip(), seen))
        for m in _HEADING_RE.finditer(markdown_text)
    ]


def build_section_shares(markdown_text: str) -> list[tuple[str, str, float]]:
    """(heading text, anchor slug, share of total doc length) per section —
    the data behind the minimap's proportional colour bar."""
    matches = list(_HEADING_RE.finditer(markdown_text))
    if not matches:
        return []
    seen: dict = {}
    sections = []
    for i, m in enumerate(matches):
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(markdown_text)
        text = m.group(2).strip()
        sections.append((text, _slugify(text, seen), max(end - start, 1)))
    total = sum(s[2] for s in sections) or 1
    return [(text, slug, length / total) for text, slug, length in sections]


def render_minimap(markdown_text: str) -> None:
    """Renders the minimap column: a proportional shape bar + shrinking-font outline."""
    shares = build_section_shares(markdown_text)
    outline = build_outline(markdown_text)
    if not outline:
        st.caption("No headings to map — add ## sections to your output for a minimap.")
        return

    st.caption("🗺️ Minimap")
    bar_col, list_col = st.columns([1, 5])

    with bar_col:
        bar_html = (
            '<div style="display:flex; flex-direction:column; width:12px; height:260px; '
            'border-radius:3px; overflow:hidden; border:1px solid #d0d5dd;">'
        )
        for i, (text, slug, share) in enumerate(shares):
            color = _PALETTE[i % len(_PALETTE)]
            pct = max(share * 100, 4)
            safe_text = text.replace('"', "'")
            bar_html += (
                f'<a href="#{slug}" title="{safe_text}" '
                f'style="background:{color}; height:{pct}%; display:block;"></a>'
            )
        bar_html += "</div>"
        st.markdown(bar_html, unsafe_allow_html=True)

    with list_col:
        for level, text, slug in outline:
            indent_px = (level - 1) * 10
            font_size = max(13 - level, 9)
            label = text if len(text) <= 34 else text[:33] + "…"
            st.markdown(
                f'<a href="#{slug}" style="display:block; margin-left:{indent_px}px; '
                f'font-size:{font_size}px; color:#475467; text-decoration:none; padding:1px 0;">'
                f"{label}</a>",
                unsafe_allow_html=True,
            )

st.set_page_config(
    page_title="PS 26154 — Content Transform Console",
    page_icon="🛡️",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Sidebar — connection settings
# ---------------------------------------------------------------------------

with st.sidebar:
    st.header("Backend connection")
    api_base = st.text_input(
        "API base URL",
        value=st.session_state.get("api_base", "http://localhost:8000"),
        help="Where your FastAPI backend is running.",
    )
    st.session_state["api_base"] = api_base

    api_key = st.text_input(
        "API key",
        value=st.session_state.get("api_key", ""),
        type="password",
        help="Only needed if API_AUTH_KEY is set in the backend's .env. Leave blank otherwise.",
    )
    st.session_state["api_key"] = api_key

    st.divider()

    if st.button("Check backend health", use_container_width=True):
        try:
            resp = requests.get(f"{api_base}/health", timeout=5)
            if resp.ok:
                st.success(f"Backend reachable: {resp.json()}")
            else:
                st.error(f"Backend responded with {resp.status_code}")
        except requests.exceptions.RequestException as e:
            st.error(f"Can't reach backend: {e}")

    st.divider()
    st.caption(
        "Make sure `ALLOWED_ORIGINS` in the backend's `.env` includes "
        "Streamlit's origin (default `http://localhost:8501`), and that "
        "`uvicorn app.main:app --reload` is running."
    )

# ---------------------------------------------------------------------------
# Main — input form
# ---------------------------------------------------------------------------

st.title("🛡️ PS 26154 — Content Transform Console")
st.caption("Upload source content, choose a desired output, and run the pipeline.")

with st.form("transform_form"):
    input_mode = st.radio(
        "Source input",
        ["Paste text", "Upload PDF"],
        horizontal=True,
    )

    col1, col2 = st.columns(2)

    with col1:
        if input_mode == "Paste text":
            source_content = st.text_area(
                "Source content",
                height=220,
                placeholder="Paste the advisory, report, threat intel, or article to transform...",
            )
            pdf_file = None
        else:
            pdf_file = st.file_uploader("Upload PDF", type=["pdf"])
            source_content = None
    with col2:
        output_request = st.text_area(
            "Desired output",
            height=220,
            placeholder="e.g. Turn this into a short public advisory for citizens.",
        )

    with st.expander("Advanced options"):
        source_type_hint = st.text_input(
            "Source type override (optional)",
            placeholder="e.g. threat_intel",
        )

    submitted = st.form_submit_button("Run transform", type="primary", use_container_width=True)

# ---------------------------------------------------------------------------
# Submit handling
# ---------------------------------------------------------------------------

if submitted:
    missing_source = (not source_content.strip()) if input_mode == "Paste text" else (pdf_file is None)

    if missing_source or not output_request.strip():
        source_label = "source content" if input_mode == "Paste text" else "a PDF"
        st.warning(f"Both {source_label} and desired output are required.")
    else:
        headers = {}
        if api_key.strip():
            headers["x-api-key"] = api_key.strip()

        progress = st.progress(0, text="Router: classifying source and target...")
        try:
            # Staggered progress text purely for feedback — the backend
            # runs the pipeline in one request rather than streaming stages.
            progress.progress(20, text="Router: classifying source and target...")
            time.sleep(0.3)
            progress.progress(45, text="Extraction: pulling facts from source...")
            time.sleep(0.3)
            progress.progress(70, text="Drafting: writing the target artefact...")

            if input_mode == "Paste text":
                resp = requests.post(
                    f"{api_base}/transform",
                    headers={**headers, "Content-Type": "application/json"},
                    json={
                        "source_content": source_content,
                        "output_request": output_request,
                        "source_type_hint": source_type_hint.strip() or None,
                    },
                    timeout=120,
                )
            else:
                resp = requests.post(
                    f"{api_base}/transform/pdf",
                    headers=headers,
                    files={"file": (pdf_file.name, pdf_file.getvalue(), "application/pdf")},
                    data={
                        "output_request": output_request,
                        "source_type_hint": source_type_hint.strip() or "",
                    },
                    timeout=120,
                )

            progress.progress(90, text="Compliance: checking draft...")
            time.sleep(0.2)

            if not resp.ok:
                progress.empty()
                st.error(f"Request failed: {resp.status_code} — {resp.text[:500]}")
            else:
                progress.progress(100, text="Done.")
                time.sleep(0.2)
                progress.empty()
                st.session_state["result"] = resp.json()

        except requests.exceptions.RequestException as e:
            progress.empty()
            st.error(
                f"Can't reach the backend at {api_base}. "
                f"Confirm uvicorn is running and ALLOWED_ORIGINS is set correctly.\n\n{e}"
            )

# ---------------------------------------------------------------------------
# Results
# ---------------------------------------------------------------------------

result = st.session_state.get("result")

if result:
    st.divider()
    st.subheader("Pipeline result")

    c1, c2, c3 = st.columns(3)
    c1.metric("Source type", result["source_type"])
    c2.metric("Target artefact", result["target_artefact"].replace("_", " "))
    c3.metric("Revisions", result["revisions"])

    with st.expander("Extracted facts", expanded=False):
        st.markdown(result["extracted_facts"])

    with st.expander("Compliance notes", expanded=False):
        st.write(result["compliance_notes"] or "No notes returned.")

    st.markdown("### Final output")

    doc_col, map_col = st.columns([5, 2])
    with doc_col:
        st.markdown(add_heading_anchors(result["final_output"]), unsafe_allow_html=True)
    with map_col:
        render_minimap(result["final_output"])

    dl_col1, dl_col2, dl_col3 = st.columns([1, 1, 3])
    with dl_col1:
        st.download_button(
            "Download .md",
            data=result["final_output"],
            file_name=f"{result['target_artefact']}.md",
            mime="text/markdown",
            use_container_width=True,
        )
    with dl_col2:
        if st.button("Generate PDF", use_container_width=True):
            headers = {"Content-Type": "application/json"}
            if api_key.strip():
                headers["x-api-key"] = api_key.strip()
            try:
                pdf_resp = requests.post(
                    f"{api_base}/export/pdf",
                    headers=headers,
                    json={
                        "content": result["final_output"],
                        "title": result["target_artefact"].replace("_", " ").title(),
                        "source_type": result["source_type"],
                        "target_artefact": result["target_artefact"],
                        "revisions": result["revisions"],
                        "compliance_notes": result["compliance_notes"],
                        "audit_id": result["audit_id"],
                        "audit_hash": result["audit_hash"],
                    },
                    timeout=60,
                )
                if pdf_resp.ok:
                    st.session_state["pdf_bytes"] = pdf_resp.content
                    st.session_state["pdf_audit_id"] = result["audit_id"]
                else:
                    st.error(f"PDF generation failed: {pdf_resp.status_code} — {pdf_resp.text[:300]}")
            except requests.exceptions.RequestException as e:
                st.error(f"Can't reach the backend to generate the PDF: {e}")

    # Only offer the download once the PDF matches the currently displayed result
    if st.session_state.get("pdf_bytes") and st.session_state.get("pdf_audit_id") == result["audit_id"]:
        with dl_col3:
            st.download_button(
                "⬇ Download PDF",
                data=st.session_state["pdf_bytes"],
                file_name=f"{result['target_artefact']}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )

    st.divider()
    st.caption("Audit trail")
    audit_col1, audit_col2 = st.columns(2)
    audit_col1.code(result["audit_id"], language=None)
    audit_col2.code(result["audit_hash"], language=None)
else:
    st.info("Run a transform above to see the pipeline result here.")