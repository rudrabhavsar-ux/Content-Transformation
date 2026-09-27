# PS 26154 prototype — GenAI content transformation platform

Multi-agent backend: router agent classifies the request, extraction agent
pulls facts, drafting agent writes the output, compliance agent checks it
and can send it back for revision (up to `MAX_REVISIONS`). Every run is
logged as a hash-chained row in SQLite so past entries are tamper-evident —
the "blockchain-lite" answer to the theme.

Two frontends are included: a Streamlit app for quick iteration, and a
standalone React dashboard for a more polished demo. See
[Frontends](#frontends) below.

## Folder structure

```
.
├── app/
│   ├── main.py                   # FastAPI app + routes
│   ├── schemas.py                # request/response models
│   ├── core/
│   │   ├── config.py             # reads .env via pydantic-settings
│   │   ├── logging_config.py
│   │   ├── llm_client.py         # single point of contact with Groq
│   │   └── pdf_export.py         # renders a transform result as a PDF report
│   ├── agents/
│   │   ├── router_agent.py
│   │   ├── extraction_agent.py
│   │   ├── drafting_agent.py
│   │   └── compliance_agent.py
│   ├── audit/
│   │   └── audit.py              # hash-chained SQLite log
│   └── streamlit_frontend/
│       └── streamlit_app.py
├── ledger-dashboard/              # standalone React dashboard (separate npm project)
├── data/
│   └── audit.db                  # created automatically, gitignored
├── .env                          # your local secrets, gitignored
├── .env.example                  # template — commit this instead
├── requirements.txt
└── README.md
```

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# then edit .env and set at least GROQ_API_KEY
uvicorn app.main:app --reload
```

`requirements.txt` includes `markdown` and `xhtml2pdf` for the `/export/pdf`
endpoint — both are pure Python, no external binary (wkhtmltopdf, GTK, etc.)
needed.

### Environment variables (`.env`)

| Variable | Default | Notes |
|---|---|---|
| `GROQ_API_KEY` | *(required)* | No default — the app won't start without it |
| `GROQ_MODEL` | `llama-3.3-70b-versatile` | |
| `GROQ_MAX_RETRIES` | `2` | |
| `GROQ_TIMEOUT_SECONDS` | `30` | |
| `MAX_REVISIONS` | `2` | How many times the drafting agent retries after a failed compliance check |
| `AUDIT_DB_PATH` | `./data/audit.db` | |
| `HOST` / `PORT` | `0.0.0.0` / `8000` | |
| `ENV` | `development` | |
| `ALLOWED_ORIGINS` | `http://localhost:3000` | Comma-separated. Covers the React dashboard's default port out of the box; add `http://localhost:8501` too if you're also running Streamlit |
| `API_AUTH_KEY` | *(blank)* | Leave blank for local dev; set it before any public/judge-facing deploy — every route except `/health` then requires an `x-api-key` header matching it |
| `RATE_LIMIT_PER_MINUTE` | `30` | Not yet wired into middleware — reserved for when you add rate limiting |
| `LOG_LEVEL` | `INFO` | |

## Try it

```bash
curl -X POST http://localhost:8000/transform \
  -H "Content-Type: application/json" \
  -d '{
    "source_content": "Paste a threat advisory, report, or article here...",
    "output_request": "Turn this into a short public advisory for citizens."
  }'
```

If `API_AUTH_KEY` is set in `.env`, add `-H "x-api-key: your_key"` to requests.

## Endpoints

- `POST /transform` — run the full pipeline on pasted text
- `POST /transform/pdf` — same pipeline, but source content is extracted from
  an uploaded PDF (`multipart/form-data`: `file`, `output_request`,
  optional `source_type_hint`). Rejects non-PDFs (400) and PDFs that yield
  under ~200 characters of extractable text (422 — usually a scanned/
  image-only PDF; there's no OCR here yet)
- `POST /export/pdf` — renders any `content` (markdown) plus optional audit
  metadata as a downloadable PDF report. Not part of the transform pipeline
  itself — call it with a `TransformResponse`'s fields to get a formatted
  report of a prior run
- `GET /audit/{audit_id}` — pull up a single audit row for a given run
- `GET /audit/verify/chain` — recompute the whole hash chain and confirm
  nothing's been tampered with
- `GET /health` — liveness check (no auth required)

### `TransformResponse` shape

```json
{
  "source_type": "advisory",
  "target_artefact": "press_release",
  "extracted_facts": "...",
  "draft": "...",
  "compliance_notes": "...",
  "compliance_passed": true,
  "revisions": 1,
  "final_output": "...",
  "audit_id": "uuid",
  "audit_hash": "hex hash"
}
```

`compliance_passed` reflects the compliance agent's *final* verdict after
the revise-on-fail loop — it can still be `false` if `MAX_REVISIONS` was
exhausted without a clean pass, in which case `final_output` is still
returned (not blocked), but flagged for manual review via this field and
`compliance_notes`.

## Robustness notes (what's been hardened since the first prototype)

- **Compliance JSON parsing** (`app/agents/compliance_agent.py`) — the
  compliance agent's response is parsed as JSON; if Groq returns something
  slightly malformed (truncated mid-string, a stray unescaped quote in
  `notes`), a regex fallback still recovers `passed`/`notes` from the raw
  text before giving up and failing closed. `max_tokens` was bumped to 500
  to reduce truncation risk in the first place.
- **PDF rendering of unicode punctuation** (`app/core/pdf_export.py`) — LLM
  output sometimes uses a non-breaking hyphen (U+2011) in compound words
  (`denial‑of‑service`) to stop them wrapping mid-word. `xhtml2pdf`'s core
  font only covers WinAnsi/cp1252, which doesn't include that character, so
  it was rendering as a missing-glyph box (■). Text is now normalized
  (non-breaking hyphen, figure dash, minus sign, NBSP, zero-width chars →
  plain ASCII) before rendering.

> **Known gap:** the drafting agent can occasionally return a plain refusal
> ("I'm sorry, I can't help with that") instead of a draft, and the current
> `main.py` doesn't specifically detect that — the compliance agent will
> generally score a refusal as passing (no factual/tone/sensitivity issues
> in an empty refusal), and it gets logged as `final_output` like any other
> result. If you hit this, check `compliance_passed` / `revisions` on the
> response, and consider adding a `looks_like_refusal()` guard around the
> drafting call in `_run_pipeline` before returning.

## Frontends

### Streamlit (`app/streamlit_frontend/streamlit_app.py`)

```bash
pip install -r requirements.txt
streamlit run app/streamlit_frontend/streamlit_app.py
```

Opens on **http://localhost:8501**. In the sidebar: set the **API base URL**
(default `http://localhost:8000`), an **API key** if `API_AUTH_KEY` is set,
and use **Check backend health** before running a transform. Add
`http://localhost:8501` to `ALLOWED_ORIGINS` if it's not already there.

Includes a document minimap (proportional section bar + clickable heading
outline) next to the final output, and a "Generate PDF" → "Download PDF"
flow that calls `/export/pdf`.

### React dashboard (`ledger-dashboard/`)

A separate, standalone npm project — not part of this Python package.

```bash
cd ledger-dashboard
npm install
npm run dev
```

Opens on **http://localhost:3000** — deliberately, since that's
`ALLOWED_ORIGINS`'s default, so CORS works with no `.env` change. Configure
the API base URL / key from the sidebar's **Connection settings** (stored
in the browser's `localStorage`). See `ledger-dashboard/README.md` for
details on its pages (Transform, Audit ledger, System) and how it maps to
these endpoints.

## Where to extend next

- `app/agents/router_agent.py` — the classification prompt; tighten the
  allowed categories to whatever your demo dataset actually contains
- `app/agents/*` — each agent's system prompt; this is where most of your
  differentiation (tone, domain accuracy) will come from
- `app/agents/drafting_agent.py` — see the refusal-handling gap noted above
- `app/audit/audit.py` — swap SQLite for Postgres if you want it to survive
  redeploys during the actual hackathon
- `app/core/config.py` — add any new env-driven settings here rather than
  hardcoding values in the modules that use them