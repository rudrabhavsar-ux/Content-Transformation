import { useState } from "react";
import { Activity, Loader2 } from "lucide-react";
import { health } from "../lib/api.js";

export default function SystemPage({ apiCtx }) {
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [checking, setChecking] = useState(false);
  const [latency, setLatency] = useState(null);

  async function handleCheck() {
    setChecking(true);
    setError("");
    setResult(null);
    const started = performance.now();
    try {
      const data = await health(apiCtx);
      setLatency(Math.round(performance.now() - started));
      setResult(data);
    } catch (err) {
      setError(err.message || "Backend is unreachable.");
    } finally {
      setChecking(false);
    }
  }

  return (
    <div className="max-w-2xl mx-auto px-8 py-10 space-y-6">
      <header>
        <h1 className="font-display text-3xl text-paper-50">System</h1>
        <p className="text-sm text-slate-400 mt-1">
          Confirm the backend at <span className="font-mono text-slate-300">{apiCtx.apiBase}</span> is
          reachable before running a transform.
        </p>
      </header>
      <button
        type="button"
        onClick={handleCheck}
        disabled={checking}
        className="inline-flex items-center gap-2 px-4 py-2 rounded-md text-sm bg-seal text-ink-900 font-medium hover:bg-seal-light transition-colors disabled:opacity-60"
      >
        {checking ? <Loader2 size={15} className="animate-spin" /> : <Activity size={15} />}
        Check backend health
      </button>
      {error && <p className="text-sm text-flag">{error}</p>}
      {result && (
        <div className="bg-ink-800 border border-ink-700 rounded-md p-5 text-sm space-y-2">
          <p className="text-verified">● Reachable — {latency}ms</p>
          <p className="text-slate-400">Status: {result.status}</p>
          <p className="text-slate-400">Environment: {result.env}</p>
        </div>
      )}
    </div>
  );
}
