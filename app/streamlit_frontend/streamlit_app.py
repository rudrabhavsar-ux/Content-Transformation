import time

import requests
import streamlit as st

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
    st.markdown(result["final_output"])

    dl_col1, dl_col2 = st.columns([1, 4])
    with dl_col1:
        st.download_button(
            "Download .md",
            data=result["final_output"],
            file_name=f"{result['target_artefact']}.md",
            mime="text/markdown",
            use_container_width=True,
        )

    st.divider()
    st.caption("Audit trail")
    audit_col1, audit_col2 = st.columns(2)
    audit_col1.code(result["audit_id"], language=None)
    audit_col2.code(result["audit_hash"], language=None)
else:
    st.info("Run a transform above to see the pipeline result here.")