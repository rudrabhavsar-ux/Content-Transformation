# PS 26154 prototype — GenAI content transformation platform

Multi-agent backend: router agent classifies the request, extraction agent
pulls facts, drafting agent writes the output, compliance agent checks it
and can send it back for revision (up to `MAX_REVISIONS`). Every run is
logged as a hash-chained row in SQLite so past entries are tamper-evident —
the "blockchain-lite" answer to the theme.

## Folder structure

```
.
├── app/
│   ├── main.py                   # FastAPI app + routes
│   ├── schemas.py                # request/response models
│   ├── core/
│   │   ├── config.py             # reads .env via pydantic-settings
│   │   ├── logging_config.py
│   │   └── llm_client.py         # single point of contact with Groq
│   ├── agents/
│   │   ├── router_agent.py
│   │   ├── extraction_agent.py
│   │   ├── drafting_agent.py
│   │   └── compliance_agent.py
│   └── audit/
│       └── audit.py              # hash-chained SQLite log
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

## Try it

```bash
curl -X POST http://localhost:8000/transform \
  -H "Content-Type: application/json" \
  -d '{
    "source_content": "Paste a threat advisory, report, or article here...",
    "output_request": "Turn this into a short public advisory for citizens."
  }'
```

If `API_AUTH_KEY` is set in `.env`, add `-H "X-API-Key: your_key"` to requests.

## Endpoints

- `POST /transform` — run the full pipeline
- `GET /audit/{audit_id}` — pull up a single audit row for a given run
- `GET /audit/verify/chain` — recompute the whole hash chain and confirm nothing's been tampered with
- `GET /health` — liveness check

## Where to extend next

- `app/agents/router_agent.py` — the classification prompt; tighten the
  allowed categories to whatever your demo dataset actually contains
- `app/agents/*` — each agent's system prompt; this is where most of your
  differentiation (tone, domain accuracy) will come from
- `app/audit/audit.py` — swap SQLite for Postgres if you want it to survive
  redeploys during the actual hackathon
- `app/core/config.py` — add any new env-driven settings here rather than
  hardcoding values in the modules that use them
  
 # PS 26154 — Streamlit frontend

A Streamlit UI for the FastAPI backend: paste source content and a desired
output, run the pipeline, and see the classification, extracted facts,
compliance notes, final artefact, and audit hash.

## Setup

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Opens on **http://localhost:8501**.

## Connecting to the backend

1. Run the FastAPI backend from its project root:
   ```bash
   uvicorn app.main:app --reload
   ```
2. In the backend's `.env`, make sure `ALLOWED_ORIGINS` includes Streamlit's
   origin:
   ```bash
   ALLOWED_ORIGINS=http://localhost:8501
   ```
   (restart uvicorn after changing `.env`)
3. In the Streamlit sidebar, confirm the **API base URL** matches where your
   backend is running (defaults to `http://localhost:8000`).
4. If the backend has `API_AUTH_KEY` set, paste it into the sidebar's
   **API key** field — it's sent as `x-api-key` on every request. Leave
   blank if the backend doesn't require one.
5. Use the **Check backend health** button in the sidebar to confirm
   connectivity before running a transform.

## Notes

- The progress bar during a run is client-side feedback, not real backend
  streaming — the FastAPI `/transform` endpoint returns the full pipeline
  result in one response. If you later add SSE/streaming to the backend,
  swap the `time.sleep()` placeholders for real progress events.
- Results persist in `st.session_state` so they survive Streamlit reruns
  (e.g. adjusting sidebar settings) until you run a new transform.