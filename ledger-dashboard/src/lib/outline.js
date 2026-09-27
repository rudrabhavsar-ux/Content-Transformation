const HEADING_RE = /^(#{1,4})\s+(.*)$/gm;

export function slugify(text, seen) {
  let slug = text
    .toLowerCase()
    .replace(/[^a-z0-9\s-]/g, "")
    .replace(/[\s-]+/g, "-")
    .replace(/^-+|-+$/g, "");
  if (!slug) slug = "section";
  const count = seen.get(slug) || 0;
  seen.set(slug, count + 1);
  return count ? `${slug}-${count}` : slug;
}

/** [{ level, text, slug }] for every markdown heading, in document order. */
export function buildOutline(markdown) {
  const seen = new Map();
  const outline = [];
  const re = new RegExp(HEADING_RE);
  let match;
  while ((match = re.exec(markdown)) !== null) {
    const level = match[1].length;
    const text = match[2].trim();
    outline.push({ level, text, slug: slugify(text, seen) });
  }
  return outline;
}

/** [{ text, slug, share }] — each section's fraction of the document's total
 * length, the data behind the minimap's proportional colour bar. */
export function buildSectionShares(markdown) {
  const re = new RegExp(HEADING_RE);
  const matches = [...markdown.matchAll(re)];
  if (matches.length === 0) return [];
  const seen = new Map();
  const sections = matches.map((m, i) => {
    const start = m.index;
    const end = i + 1 < matches.length ? matches[i + 1].index : markdown.length;
    const text = m[2].trim();
    return { text, slug: slugify(text, seen), length: Math.max(end - start, 1) };
  });
  const total = sections.reduce((sum, s) => sum + s.length, 0) || 1;
  return sections.map((s) => ({ ...s, share: s.length / total }));
}
