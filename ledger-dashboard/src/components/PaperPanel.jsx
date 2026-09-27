export default function PaperPanel({ tab, children, className = "" }) {
  return (
    <div className={`relative ${className}`}>
      {tab && (
        <div className="absolute -top-2.5 left-4 z-10 bg-paper-100 text-paper-ink/70 text-xs px-2.5 py-1 rounded-t-sm">
          {tab}
        </div>
      )}
      <div className={`bg-paper-50 border border-paper-100 rounded-sm shadow-paper p-4 ${tab ? "pt-5" : ""}`}>
        {children}
      </div>
    </div>
  );
}
