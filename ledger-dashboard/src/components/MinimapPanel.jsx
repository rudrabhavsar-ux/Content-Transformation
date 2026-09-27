import { buildOutline, buildSectionShares } from "../lib/outline";

const PALETTE = ["#C9973C", "#2E9C87", "#5B8DBE", "#8B93A7", "#C1503F"];

export default function MinimapPanel({ markdown }) {
  const outline = buildOutline(markdown || "");
  const shares = buildSectionShares(markdown || "");

  if (outline.length === 0) {
    return (
      <p className="text-xs text-slate-500 italic leading-relaxed">
        No headings to map — sections will appear here once the draft includes them.
      </p>
    );
  }

  return (
    <div className="flex gap-3">
      <div
        className="flex flex-col w-2.5 rounded-full overflow-hidden border border-ink-700 shrink-0"
        style={{ height: 220 }}
      >
        {shares.map((s, i) => (
          <a
            key={s.slug}
            href={`#${s.slug}`}
            title={s.text}
            className="block"
            style={{ background: PALETTE[i % PALETTE.length], height: `${Math.max(s.share * 100, 4)}%` }}
          />
        ))}
      </div>
      <ul className="space-y-1 min-w-0">
        {outline.map((h) => (
          <li key={h.slug} style={{ marginLeft: (h.level - 1) * 10 }}>
            <a
              href={`#${h.slug}`}
              className="block text-slate-400 hover:text-seal transition-colors truncate"
              style={{ fontSize: Math.max(13 - h.level, 10) }}
            >
              {h.text}
            </a>
          </li>
        ))}
      </ul>
    </div>
  );
}
