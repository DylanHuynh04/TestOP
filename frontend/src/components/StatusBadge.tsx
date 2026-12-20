import React from "react";

interface BadgeStyle {
  bg: string;
  text: string;
  dot: string;
  label?: string;
}

const BADGE_MAP: Record<string, BadgeStyle> = {
  ok: { bg: "bg-emerald-50", text: "text-emerald-800", dot: "bg-emerald-600", label: "Healthy" },
  SYNCED: { bg: "bg-emerald-50", text: "text-emerald-800", dot: "bg-emerald-600", label: "Synced" },
  COMPLETED: { bg: "bg-emerald-50", text: "text-emerald-800", dot: "bg-emerald-600", label: "Completed" },
  ADDED: { bg: "bg-emerald-50", text: "text-emerald-800", dot: "bg-emerald-600", label: "Added" },
  UPDATED: { bg: "bg-sky-50", text: "text-sky-800", dot: "bg-sky-600", label: "Updated" },
  RUNNING: { bg: "bg-sky-50", text: "text-sky-800", dot: "bg-sky-600", label: "Running" },
  degraded: { bg: "bg-amber-50", text: "text-amber-800", dot: "bg-amber-600", label: "Degraded" },
  PENDING: { bg: "bg-amber-50", text: "text-amber-800", dot: "bg-amber-600", label: "Pending" },
  PARTIAL_FAILED: { bg: "bg-amber-50", text: "text-amber-800", dot: "bg-amber-600", label: "Partial failure" },
  unconfigured: { bg: "bg-amber-50", text: "text-amber-800", dot: "bg-amber-600", label: "Unconfigured" },
  SKIPPED: { bg: "bg-surface-subtle", text: "text-ink-secondary", dot: "bg-ink-muted", label: "Skipped" },
  FAILED: { bg: "bg-rose-50", text: "text-rose-800", dot: "bg-rose-600", label: "Failed" },
  error: { bg: "bg-rose-50", text: "text-rose-800", dot: "bg-rose-600", label: "Unreachable" },
};

export const StatusBadge: React.FC<{ status: string; labelOverride?: string }> = ({
  status,
  labelOverride,
}) => {
  const style = BADGE_MAP[status] ?? {
    bg: "bg-surface-subtle",
    text: "text-ink-secondary",
    dot: "bg-ink-muted",
  };
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium ${style.bg} ${style.text}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${style.dot}`} aria-hidden="true" />
      <span>{labelOverride ?? style.label ?? status}</span>
    </span>
  );
};
