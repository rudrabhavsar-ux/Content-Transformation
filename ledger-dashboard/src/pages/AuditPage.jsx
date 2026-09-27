import { useEffect, useState } from "react";
import { Search, Link2, ShieldCheck, ShieldAlert, Loader2 } from "lucide-react";
import { getAudit, verifyChain } from "../lib/api.js";

export default function AuditPage({ apiCtx, initialAuditId }) {
  const [auditId, setAuditId] = useState(initialAuditId || "");
  const [entry, setEntry] = useState(null);
  const [entryError, setEntryError] = useState("");
  const [loadingEntry, setLoadingEntry] = useState(false);

  const [chainResult, setChainResult] = useState(null);
  const [chainError, setChainError] = useState("");
  const [verifying, setVerifying] = useState(false);

  useEffect(() => {
    if (initialAuditId) setAuditId(initialAuditId);
  }, [initialAuditId]);

  async function handleLookup(e) {
    e.preventDefault();
    if (!auditId.trim()) return;
    setLoadingEntry(true);
    setEntryError("");
    setEntry(null);
    try {
      const data = await getAudit(auditId.trim(), apiCtx);
      setEntry(data);
    } catch (err) {
      setEntryError(err.message || "Could not find that audit entry.");
    } finally {
      setLoadingEntry(false);
    }
  }

  async function handleVerify() {
    setVerifying(true);
    setChainError("");
    setChainResult(null);
    try {
      const data = await verifyChain(apiCtx);
      setChainResult(data);
    } catch (err) {
      setChainError(err.message || "Could not reach the audit chain.");
    } finally {
      setVerifying(false);
    }
  }

  return (
    <div className="max-w-4xl mx-auto px-8 py-10 space-y-12">
      <header>
        <h1 className="font-display text-3xl text-paper-50">Audit ledger</h1>
        <p className="text-sm text-slate-400 mt-1 max-w-xl">
          Every run is written to a hash-chained log — each entry's hash depends on the one
          before it, so altering any past record breaks every hash that follows.
        </p>
      </header>

      <section className="space-y-4">
        <h2 className="text-sm text-slate-300 flex items-center gap-2">
          <Link2 size={15} /> Chain integrity
        </h2>
        <button
          type="button"
          onClick={handleVerify}
          disabled={verifying}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-md text-sm bg-seal text-ink-900 font-medium hover:bg-seal-light transition-colors disabled:opacity-60"
        >
          {verifying && <Loader2 size={15} className="animate-spin" />}
          Verify chain integrity
        </button>
        {chainError && <p className="text-sm text-flag">{chainError}</p>}
        {chainResult && (
          <div
            className={`inline-flex items-center gap-2 px-4 py-2.5 rounded-md text-sm border ${
              chainResult.valid
                ? "bg-verified/10 border-verified/40 text-verified"
                : "bg-flag/10 border-flag/40 text-flag"
            }`}
          >
            {chainResult.valid ? <ShieldCheck size={16} /> : <ShieldAlert size={16} />}
            {chainResult.valid
              ? `Chain intact — ${chainResult.entries_checked} entries verified`
              : `Broken at ${chainResult.broken_at} — ${chainResult.reason}`}
          </div>
        )}
      </section>

      <section className="space-y-4">
        <h2 className="text-sm text-slate-300">Look up an entry</h2>
        <form onSubmit={handleLookup} className="flex gap-2 max-w-xl">
          <input
            value={auditId}
            onChange={(e) => setAuditId(e.target.value)}
            placeholder="Audit ID"
            className="flex-1 bg-ink-800 border border-ink-700 rounded-md px-3 py-2 text-sm font-mono text-paper-50 focus:outline-none focus:ring-1 focus:ring-seal"
          />
          <button
            type="submit"
            disabled={loadingEntry}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-md text-sm border border-ink-600 text-paper-50 hover:bg-ink-700 transition-colors disabled:opacity-60"
          >
            {loadingEntry ? <Loader2 size={15} className="animate-spin" /> : <Search size={15} />}
            Look up
          </button>
        </form>
        {entryError && <p className="text-sm text-flag">{entryError}</p>}
        {entry && (
          <div className="bg-ink-800 border border-ink-700 rounded-md p-5 space-y-3 text-sm">
            <Row label="Source type" value={entry.source_type} />
            <Row label="Target artefact" value={entry.target_artefact?.replace(/_/g, " ")} />
            <Row label="Timestamp" value={new Date(entry.timestamp * 1000).toLocaleString()} />
            <Row label="Input hash" value={entry.input_hash} mono />
            <Row label="Output hash" value={entry.output_hash} mono />
            <Row label="Previous hash" value={entry.prev_hash} mono />
            <Row label="Chain hash" value={entry.chain_hash} mono />
          </div>
        )}
      </section>
    </div>
  );
}

function Row({ label, value, mono }) {
  return (
    <div className="flex items-start gap-4">
      <span className="w-32 shrink-0 text-slate-500 text-xs pt-0.5">{label}</span>
      <span className={`text-paper-50 break-all ${mono ? "font-mono text-xs" : ""}`}>{value}</span>
    </div>
  );
}
