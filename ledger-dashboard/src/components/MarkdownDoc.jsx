import { useMemo } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { slugify } from "../lib/outline";

function getNodeText(node) {
  if (typeof node === "string" || typeof node === "number") return String(node);
  if (Array.isArray(node)) return node.map(getNodeText).join("");
  if (node && typeof node === "object" && "props" in node) return getNodeText(node.props.children);
  return "";
}

export default function MarkdownDoc({ children, className = "" }) {
  // Built fresh each render so duplicate-heading numbering stays deterministic
  // for this exact content, matching the minimap's own slug generation.
  const components = useMemo(() => {
    const seen = new Map();
    const heading = (Tag) =>
      function Heading({ children: kids }) {
        const id = slugify(getNodeText(kids).trim(), seen);
        return <Tag id={id}>{kids}</Tag>;
      };
    return {
      h1: heading("h1"),
      h2: heading("h2"),
      h3: heading("h3"),
      h4: heading("h4"),
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [children]);

  return (
    <div className={`prose-doc ${className}`}>
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
        {children || ""}
      </ReactMarkdown>
    </div>
  );
}
