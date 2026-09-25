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
