import React, { useState } from "react";
import { Check, Copy } from "lucide-react";

/**
 * Lightweight, XSS-safe Markdown renderer for assistant messages.
 * Supports headings, bullet/numbered lists, bold, inline code, fenced code blocks, and links.
 */
function renderInline(text: string): React.ReactNode[] {
  const nodes: React.ReactNode[] = [];
  const pattern = /(\*\*[^*]+\*\*|`[^`]+`|\[[^\]]+\]\(https?:\/\/[^\s)]+\))/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;

  while ((match = pattern.exec(text)) !== null) {
    if (match.index > lastIndex) {
      nodes.push(text.slice(lastIndex, match.index));
    }
    const token = match[0];
    if (token.startsWith("**") && token.endsWith("**")) {
      nodes.push(
        <strong key={match.index} className="font-semibold text-ink">
          {token.slice(2, -2)}
        </strong>
      );
    } else if (token.startsWith("`") && token.endsWith("`")) {
      nodes.push(
        <code
          key={match.index}
          className="rounded bg-surface-subtle px-1 py-0.5 font-mono text-[12px] text-ink"
        >
          {token.slice(1, -1)}
        </code>
      );
    } else if (token.startsWith("[")) {
      const linkMatch = /^\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)$/.exec(token);
      if (linkMatch) {
        nodes.push(
          <a
            key={match.index}
            href={linkMatch[2]}
            target="_blank"
            rel="noreferrer"
            className="text-accent underline decoration-accent/40 hover:text-accent-hover"
          >
            {linkMatch[1]}
          </a>
        );
      } else {
        nodes.push(token);
      }
    }
    lastIndex = pattern.lastIndex;
  }

  if (lastIndex < text.length) {
    nodes.push(text.slice(lastIndex));
  }
  return nodes;
}

const CodeBlock: React.FC<{ code: string; language?: string }> = ({ code, language }) => {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    await navigator.clipboard?.writeText(code).catch(() => undefined);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1800);
  };

  return (
    <div className="my-2 overflow-hidden rounded-control border border-line bg-surface-subtle">
      <div className="flex items-center justify-between border-b border-line px-3 py-1.5 text-[11px] text-ink-muted">
        <span className="font-mono">{language || "code"}</span>
        <button
          type="button"
          onClick={handleCopy}
          className="inline-flex items-center gap-1 hover:text-ink"
        >
          {copied ? <Check className="h-3 w-3 text-emerald-700" /> : <Copy className="h-3 w-3" />}
          {copied ? "Copied" : "Copy"}
        </button>
      </div>
      <pre className="overflow-x-auto p-3 font-mono text-xs leading-relaxed text-ink">
        <code>{code}</code>
      </pre>
    </div>
  );
};

export const MarkdownMessage: React.FC<{ content: string }> = ({ content }) => {
  const blocks = content.split(/```/);

  return (
    <div className="space-y-2 text-sm leading-relaxed text-ink max-w-[68ch]">
      {blocks.map((block, bIdx) => {
        if (bIdx % 2 === 1) {
          const firstNewline = block.indexOf("\n");
          const language = firstNewline >= 0 ? block.slice(0, firstNewline).trim() : "";
          const code = firstNewline >= 0 ? block.slice(firstNewline + 1).trimEnd() : block.trimEnd();
          return <CodeBlock key={bIdx} code={code} language={language} />;
        }

        const lines = block.split("\n");
        const elements: React.ReactNode[] = [];
        let listBuffer: { type: "ul" | "ol"; items: string[] } | null = null;

        const flushList = (keyPrefix: string) => {
          if (!listBuffer) return;
          const Tag = listBuffer.type;
          elements.push(
            <Tag
              key={`${keyPrefix}-list-${elements.length}`}
              className={`space-y-1 pl-5 ${Tag === "ul" ? "list-disc" : "list-decimal"}`}
            >
              {listBuffer.items.map((item, i) => (
                <li key={i}>{renderInline(item)}</li>
              ))}
            </Tag>
          );
          listBuffer = null;
        };

        lines.forEach((rawLine, lIdx) => {
          const line = rawLine.trim();
          if (!line) {
            flushList(`${bIdx}-${lIdx}`);
            return;
          }
          // Skip redundant raw "Article URL:" lines since we render structured citation links below
          if (/^Article URL:\s*https?:\/\//i.test(line)) {
            flushList(`${bIdx}-${lIdx}`);
            return;
          }

          if (line.startsWith("### ")) {
            flushList(`${bIdx}-${lIdx}`);
            elements.push(
              <h4 key={`${bIdx}-${lIdx}`} className="pt-1 text-sm font-semibold text-ink">
                {renderInline(line.slice(4))}
              </h4>
            );
          } else if (line.startsWith("## ") || line.startsWith("# ")) {
            flushList(`${bIdx}-${lIdx}`);
            const text = line.replace(/^#+\s+/, "");
            elements.push(
              <h3 key={`${bIdx}-${lIdx}`} className="pt-1 text-[15px] font-semibold text-ink">
                {renderInline(text)}
              </h3>
            );
          } else if (/^[-•*]\s+/.test(line)) {
            if (!listBuffer || listBuffer.type !== "ul") {
              flushList(`${bIdx}-${lIdx}`);
              listBuffer = { type: "ul", items: [] };
            }
            listBuffer.items.push(line.replace(/^[-•*]\s+/, ""));
          } else if (/^\d+\.\s+/.test(line)) {
            if (!listBuffer || listBuffer.type !== "ol") {
              flushList(`${bIdx}-${lIdx}`);
              listBuffer = { type: "ol", items: [] };
            }
            listBuffer.items.push(line.replace(/^\d+\.\s+/, ""));
          } else {
            flushList(`${bIdx}-${lIdx}`);
            elements.push(<p key={`${bIdx}-${lIdx}`}>{renderInline(line)}</p>);
          }
        });

        flushList(`${bIdx}-end`);
        return <React.Fragment key={bIdx}>{elements}</React.Fragment>;
      })}
    </div>
  );
};

