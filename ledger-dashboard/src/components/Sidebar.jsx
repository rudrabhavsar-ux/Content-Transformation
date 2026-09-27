import { FileText, ShieldCheck, Activity, Settings2 } from "lucide-react";

const NAV = [
  { id: "transform", label: "Transform", icon: FileText },
  { id: "audit", label: "Audit ledger", icon: ShieldCheck },
  { id: "system", label: "System", icon: Activity },
];

export default function Sidebar({ view, onNavigate, onOpenSettings }) {
  return (
    <aside className="w-60 shrink-0 bg-ink-800 border-r border-ink-700 flex flex-col">
      <div className="px-6 py-6 border-b border-ink-700">
        <div className="font-display italic text-2xl text-paper-50">Ledger</div>
        <p className="text-[11px] text-slate-400 mt-1 leading-snug">
          Content transformation &amp; compliance — PS 26154
        </p>
      </div>
      <nav className="flex-1 px-3 py-4 space-y-1">
        {NAV.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            type="button"
            onClick={() => onNavigate(id)}
            className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-md text-sm transition-colors ${
              view === id
                ? "bg-ink-700 text-paper-50"
                : "text-slate-400 hover:text-paper-50 hover:bg-ink-700/60"
            }`}
          >
            <Icon size={16} strokeWidth={1.75} />
            {label}
          </button>
        ))}
      </nav>
      <div className="px-3 py-4 border-t border-ink-700">
        <button
          type="button"
          onClick={onOpenSettings}
          className="w-full flex items-center gap-3 px-3 py-2.5 rounded-md text-sm text-slate-400 hover:text-paper-50 hover:bg-ink-700/60 transition-colors"
        >
          <Settings2 size={16} strokeWidth={1.75} />
          Connection settings
        </button>
      </div>
    </aside>
  );
}
