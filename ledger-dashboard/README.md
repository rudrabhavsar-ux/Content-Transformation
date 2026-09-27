# Ledger — dashboard for the content transformation & compliance platform (PS 26154)

A React dashboard for the FastAPI backend in your `SIH` project: run transforms, watch the
Router → Extraction → Drafting → Compliance → Audit pipeline live, review the compliance verdict,
browse the output with a minimap, download it as Markdown or PDF, and verify the audit hash chain.

## Setup

```bash
npm install
npm run dev
```

Open the URL Vite prints (defaults to **http://localhost:3000** — chosen deliberately, see below).

## Connecting to the backend

1. Make sure the FastAPI backend is running: `uvicorn app.main:app --reload` (from your `SIH` project root).
2. This dashboard's dev server runs on port **3000** on purpose, because your backend's
   `app/core/config.py` defaults `ALLOWED_ORIGINS` to `http://localhost:3000` — so CORS works with
   no `.env` change needed. If you run the dashboard on a different port, add that origin to
   `ALLOWED_ORIGINS` in the backend's `.env` (comma-separated for multiple origins).
3. In the dashboard, click **Connection settings** in the sidebar and confirm the **API base URL**
   (default `http://localhost:8000`). If your backend has `API_AUTH_KEY` set, enter it as the
   **API key** too — it's sent as the `x-api-key` header and stored only in this browser
   (`localStorage`).
4. Use the **System** page to sanity-check the connection (`GET /health`) before running a
   transform.

## What's here

- **Transform** (`/`) — paste text or upload a PDF, describe the desired output, run the pipeline.
  The stage tracker animates while the request is in flight; results show extracted facts, the
  compliance verdict as a stamp, the final output with a minimap, and Download `.md` / Generate
  PDF actions (the PDF is rendered server-side via your `/export/pdf` endpoint).
- **Audit ledger** — verify the full hash chain (`GET /audit/verify/chain`) or look up a single
  entry by ID (`GET /audit/{id}`). Running a transform on the Transform page pre-fills the last
  audit ID here.
- **System** — a simple `/health` ping with latency.

## Notes

- No router library — view switching is plain React state, since this is a small, flat app.
- `react-markdown` + `remark-gfm` render the extracted facts and final output; heading IDs are
  generated with the same slugify logic the minimap uses, so minimap links jump to the right
  section.
- Settings (API base URL, API key) persist in `localStorage`, scoped to this browser only.
