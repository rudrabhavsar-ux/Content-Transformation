export default function ComplianceStamp({ passed, notes }) {
  return (
    <div className="flex items-start gap-5">
      <div
        className={`shrink-0 w-24 h-24 rounded-full flex items-center justify-center text-center -rotate-6 select-none ${
          passed ? "text-verified" : "text-flag"
        }`}
        style={{
          borderStyle: "double",
          borderWidth: 5,
          borderColor: "currentColor",
        }}
      >
        <span className="font-display italic text-[13px] leading-tight px-1">
          {passed ? "Verified" : "Flagged"}
        </span>
      </div>
      <p className="text-sm text-slate-300 pt-3 max-w-md">{notes || "No notes returned."}</p>
    </div>
  );
}
