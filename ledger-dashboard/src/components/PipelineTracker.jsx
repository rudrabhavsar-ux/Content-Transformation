import { Check, X } from "lucide-react";

const STAGES = ["Router", "Extraction", "Drafting", "Compliance", "Audit"];

/**
 * status: "idle" | "running" | "done" | "error"
 * activeIndex: which stage is currently lit while running (0-4)
 */
export default function PipelineTracker({ status, activeIndex, revisions = 0 }) {
  return (
    <div className="flex items-start">
      {STAGES.map((label, i) => {
        const complete = status === "done" || (status !== "idle" && i < activeIndex);
        const isActive = status === "running" && i === activeIndex;
        const isError = status === "error" && i === activeIndex;

        return (
          <div key={label} className="flex items-center flex-1 last:flex-none">
            <div className="flex flex-col items-center gap-1.5 w-16">
              <div
                className={`w-7 h-7 rounded-full border flex items-center justify-center text-[11px] transition-colors duration-300 ${
                  complete
                    ? "bg-verified/15 border-verified text-verified"
                    : isError
                      ? "bg-flag/15 border-flag text-flag"
                      : isActive
                        ? "bg-seal/15 border-seal text-seal animate-pulse"
                        : "border-ink-600 text-slate-400"
                }`}
              >
                {complete ? <Check size={13} /> : isError ? <X size={13} /> : i + 1}
              </div>
              <span
                className={`text-[11px] text-center leading-tight ${
                  complete || isActive || isError ? "text-paper-50" : "text-slate-500"
                }`}
              >
                {label}
                {label === "Drafting" && revisions > 0 ? ` ×${revisions + 1}` : ""}
              </span>
            </div>
            {i < STAGES.length - 1 && (
              <div
                className={`h-px flex-1 -mt-4 transition-colors duration-500 ${
                  complete ? "bg-verified" : "bg-ink-600"
                }`}
              />
            )}
          </div>
        );
      })}
    </div>
  );
}
