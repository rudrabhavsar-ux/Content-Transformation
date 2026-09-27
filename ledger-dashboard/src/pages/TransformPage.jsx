import { useEffect, useRef, useState } from "react";
import { UploadCloud, Download, FileDown, Loader2 } from "lucide-react";
import PaperPanel from "../components/PaperPanel.jsx";
import PipelineTracker from "../components/PipelineTracker.jsx";
import ComplianceStamp from "../components/ComplianceStamp.jsx";
import MarkdownDoc from "../components/MarkdownDoc.jsx";
import MinimapPanel from "../components/MinimapPanel.jsx";
import { transformText, transformPdf, exportPdf } from "../lib/api.js";

const SOURCE_HINTS = [
  { value: "", label: "Auto-detect" },
  { value: "advisory", label: "Security advisory" },
  { value: "press_release", label: "Press release" },
  { value: "report", label: "Report" },
  { value: "email", label: "Email" },
  { value: "free_form_prompt", label: "Free-form prompt" },
];

function titleCase(s) {
  return s.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

export default function TransformPage({ apiCtx, onResult }) {
  const [mode, setMode] = useState("text");
  const [sourceContent, setSourceContent] = useState("");
  const [pdfFile, setPdfFile] = useState(null);
  const [outputRequest, setOutputRequest] = useState("");
  const [sourceTypeHint, setSourceTypeHint] = useState("");

  const [status, setStatus] = useState("idle"); // idle | running | done | error
  const [activeIndex, setActiveIndex] = useState(0);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  const [pdfBlobUrl, setPdfBlobUrl] = useState(null);
  const [generatingPdf, setGeneratingPdf] = useState(false);
  const [pdfError, setPdfError] = useState("");

  const progressTimer = useRef(null);
  useEffect(() => () => clearInterval(progressTimer.current), []);

  function startProgress() {
    setActiveIndex(0);
    let i = 0;
    progressTimer.current = setInterval(() => {
      // Holds at "Compliance" until the real response lands — the actual
      // revise-on-fail loop can take a variable number of round trips.
      i = Math.min(i + 1, 3);
      setActiveIndex(i);
    }, 800);
  }
  function stopProgress() {
    clearInterval(progressTimer.current);
  }

  async function handleSubmit(e) {
    e.preventDefault();
    if (!outputRequest.trim()) {
      setError("Describe the output you want before running the transform.");
      return;
    }
    setError("");
    setResult(null);
    setPdfBlobUrl(null);
    setPdfError("");
    setStatus("running");
    startProgress();

    try {
      let data;
      if (mode === "pdf") {
        if (!pdfFile) throw new Error("Choose a PDF file first.");
        const form = new FormData();
        form.append("file", pdfFile);
        form.append("output_request", outputRequest);
        if (sourceTypeHint) form.append("source_type_hint", sourceTypeHint);
        data = await transformPdf(form, apiCtx);
      } else {
        if (!sourceContent.trim()) throw new Error("Paste some source content first.");
        data = await transformText(
          {
            source_content: sourceContent,
            output_request: outputRequest,
            source_type_hint: sourceTypeHint || null,
          },
          apiCtx
        );
      }
      stopProgress();
      setActiveIndex(5);
      setStatus("done");
      setResult(data);
      onResult?.(data);
    } catch (err) {
      stopProgress();
      setStatus("error");
      setError(err.message || "Something went wrong.");
    }
  }

  async function handleGeneratePdf() {
    if (!result) return;
    setGeneratingPdf(true);
    setPdfError("");
    try {
      const blob = await exportPdf(
        {
          content: result.final_output,
          title: titleCase(result.target_artefact),
          source_type: result.source_type,
          target_artefact: result.target_artefact,
          revisions: result.revisions,
          compliance_notes: result.compliance_notes,
          audit_id: result.audit_id,
          audit_hash: result.audit_hash,
        },
        apiCtx
      );
      setPdfBlobUrl(URL.createObjectURL(blob));
    } catch (err) {
      setPdfError(err.message || "Could not generate the PDF.");
    } finally {
      setGeneratingPdf(false);
    }
  }

  function handleDownloadMd() {
    if (!result) return;
    const blob = new Blob([result.final_output], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${result.target_artefact}.md`;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="max-w-5xl mx-auto px-8 py-10 space-y-10">
      <header>
        <h1 className="font-display text-3xl text-paper-50">Transform</h1>
        <p className="text-sm text-slate-400 mt-1 max-w-xl">
          Turn a source document into a compliant, audit-logged artefact through the router,
          extraction, drafting, and compliance agents.
        </p>
      </header>

      <form onSubmit={handleSubmit} className="space-y-8">
        <div className="flex gap-2 text-sm">
          {[
            { id: "text", label: "Paste text" },
            { id: "pdf", label: "Upload PDF" },
          ].map((t) => (
            <button
              type="button"
              key={t.id}
              onClick={() => setMode(t.id)}
              className={`px-3 py-1.5 rounded-md transition-colors ${
                mode === t.id ? "bg-ink-700 text-paper-50" : "text-slate-400 hover:text-paper-50"
              }`}
            >
              {t.label}
            </button>
          ))}
        </div>

        <div className="grid md:grid-cols-2 gap-8 pt-2">
          <PaperPanel tab="Source content">
            {mode === "text" ? (
              <textarea
                value={sourceContent}
                onChange={(e) => setSourceContent(e.target.value)}
                rows={9}
                placeholder="Paste the CVE advisory, report, or raw notes to transform…"
                className="w-full bg-transparent text-paper-ink placeholder:text-paper-ink/40 text-sm leading-relaxed resize-none focus:outline-none"
              />
            ) : (
              <label className="flex flex-col items-center justify-center gap-2 h-[184px] border border-dashed border-paper-ink/25 rounded-sm cursor-pointer hover:border-seal transition-colors">
                <UploadCloud size={22} className="text-paper-ink/50" />
                <span className="text-sm text-paper-ink/70">
                  {pdfFile ? pdfFile.name : "Click to choose a PDF"}
                </span>
                <input
                  type="file"
                  accept="application/pdf"
                  className="hidden"
                  onChange={(e) => setPdfFile(e.target.files?.[0] ?? null)}
                />
              </label>
            )}
          </PaperPanel>

          <PaperPanel tab="Desired output">
            <textarea
              value={outputRequest}
              onChange={(e) => setOutputRequest(e.target.value)}
              rows={9}
              placeholder="e.g. Turn this into a press release for our security bulletin."
              className="w-full bg-transparent text-paper-ink placeholder:text-paper-ink/40 text-sm leading-relaxed resize-none focus:outline-none"
            />
          </PaperPanel>
        </div>

        <details className="text-sm">
          <summary className="cursor-pointer text-slate-400 hover:text-paper-50 w-fit">
            Advanced options
          </summary>
          <div className="mt-3 max-w-xs">
            <label className="block text-xs text-slate-400 mb-1">Source type override</label>
            <select
              value={sourceTypeHint}
              onChange={(e) => setSourceTypeHint(e.target.value)}
              className="w-full bg-ink-800 border border-ink-700 rounded-md px-3 py-2 text-sm text-paper-50 focus:outline-none focus:ring-1 focus:ring-seal"
            >
              {SOURCE_HINTS.map((h) => (
                <option key={h.value} value={h.value}>
                  {h.label}
                </option>
              ))}
            </select>
          </div>
        </details>

        {error && (
          <p className="text-sm text-flag bg-flag/10 border border-flag/30 rounded-md px-4 py-2.5">
            {error}
          </p>
        )}

        <div className="space-y-5">
          <button
            type="submit"
            disabled={status === "running"}
            className="inline-flex items-center gap-2 bg-seal text-ink-900 font-medium text-sm px-5 py-2.5 rounded-md hover:bg-seal-light transition-colors disabled:opacity-60 disabled:cursor-not-allowed"
          >
            {status === "running" && <Loader2 size={15} className="animate-spin" />}
            Run transform
          </button>

          {status !== "idle" && (
            <PipelineTracker status={status} activeIndex={activeIndex} revisions={result?.revisions ?? 0} />
          )}
        </div>
      </form>

      {result && (
        <section className="space-y-8 pt-8 border-t border-ink-700">
          <div className="flex flex-wrap gap-x-10 gap-y-3 text-sm">
            <Stat label="Source type" value={result.source_type} />
            <Stat label="Target artefact" value={result.target_artefact.replace(/_/g, " ")} />
            <Stat label="Revisions" value={String(result.revisions)} />
            <Stat label="Audit ID" value={result.audit_id} mono />
          </div>

          <details>
            <summary className="cursor-pointer text-sm text-slate-300 hover:text-paper-50">
              Extracted facts
            </summary>
            <PaperPanel className="mt-3">
              <MarkdownDoc>{result.extracted_facts}</MarkdownDoc>
            </PaperPanel>
          </details>

          <div>
            <h3 className="text-sm text-slate-300 mb-3">Compliance review</h3>
            <ComplianceStamp passed={result.compliance_passed} notes={result.compliance_notes} />
          </div>

          <div>
            <h3 className="font-display text-xl text-paper-50 mb-4">Final output</h3>
            <div className="grid md:grid-cols-[1fr_180px] gap-6">
              <PaperPanel>
                <MarkdownDoc>{result.final_output}</MarkdownDoc>
              </PaperPanel>
              <div className="pt-1">
                <p className="text-xs text-slate-400 mb-3">Minimap</p>
                <MinimapPanel markdown={result.final_output} />
              </div>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={handleDownloadMd}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-md text-sm border border-ink-600 text-paper-50 hover:bg-ink-700 transition-colors"
            >
              <Download size={15} /> Download .md
            </button>
            <button
              type="button"
              onClick={handleGeneratePdf}
              disabled={generatingPdf}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-md text-sm border border-ink-600 text-paper-50 hover:bg-ink-700 transition-colors disabled:opacity-60"
            >
              {generatingPdf ? <Loader2 size={15} className="animate-spin" /> : <FileDown size={15} />}
              {generatingPdf ? "Generating…" : "Generate PDF"}
            </button>
            {pdfBlobUrl && (
              <a
                href={pdfBlobUrl}
                download={`${result.target_artefact}.pdf`}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-md text-sm bg-verified/15 text-verified border border-verified/40 hover:bg-verified/25 transition-colors"
              >
                <Download size={15} /> Download PDF
              </a>
            )}
          </div>
          {pdfError && <p className="text-sm text-flag">{pdfError}</p>}

          <p className="text-xs text-slate-500 pt-4 border-t border-ink-700 font-mono break-all">
            Audit hash {result.audit_hash}
          </p>
        </section>
      )}
    </div>
  );
}

function Stat({ label, value, mono }) {
  return (
    <div>
      <p className="text-[11px] text-slate-500 mb-0.5">{label}</p>
      <p className={`text-paper-50 ${mono ? "font-mono text-xs" : "text-sm"}`}>{value}</p>
    </div>
  );
}
