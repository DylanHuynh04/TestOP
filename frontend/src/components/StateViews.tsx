import React from "react";
import { AlertCircle, Inbox, RotateCw } from "lucide-react";
import { Button } from "./ui/Button";

export const Skeleton: React.FC<{ className?: string }> = ({ className = "" }) => (
  <div
    aria-hidden="true"
    className={`animate-pulse rounded bg-surface-subtle ${className}`}
  />
);

export const SkeletonTable: React.FC<{ rows?: number; cols?: number }> = ({
  rows = 5,
  cols = 5,
}) => (
  <div
    className="overflow-hidden rounded-panel border border-line bg-surface"
    aria-busy="true"
    aria-label="Loading table data"
  >
    <div className="border-b border-line bg-surface-subtle/60 px-4 py-3">
      <Skeleton className="h-3.5 w-1/3" />
    </div>
    <div className="divide-y divide-line">
      {Array.from({ length: rows }).map((_, rIdx) => (
        <div key={rIdx} className="grid gap-4 px-4 py-3.5" style={{ gridTemplateColumns: `repeat(${cols}, minmax(0, 1fr))` }}>
          {Array.from({ length: cols }).map((__, cIdx) => (
            <Skeleton key={cIdx} className="h-4 w-4/5" />
          ))}
        </div>
      ))}
    </div>
  </div>
);

export const LoadingView: React.FC<{ label?: string }> = ({ label = "Loading…" }) => (
  <div className="space-y-4" aria-busy="true" aria-label={label}>
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {Array.from({ length: 4 }).map((_, i) => (
        <div key={i} className="rounded-panel border border-line bg-surface p-4 space-y-2">
          <Skeleton className="h-3 w-24" />
          <Skeleton className="h-7 w-16" />
        </div>
      ))}
    </div>
    <SkeletonTable rows={4} cols={4} />
  </div>
);

export const ErrorView: React.FC<{
  title?: string;
  message: string;
  onRetry?: () => void;
}> = ({ title = "Unable to load data", message, onRetry }) => (
  <div
    role="alert"
    className="flex flex-col gap-3 rounded-panel border border-rose-200 bg-rose-50/70 p-4 sm:flex-row sm:items-center sm:justify-between"
  >
    <div className="flex items-start gap-2.5">
      <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-700" aria-hidden="true" />
      <div>
        <p className="text-sm font-medium text-rose-900">{title}</p>
        <p className="mt-0.5 text-xs text-rose-800">{message}</p>
      </div>
    </div>
    {onRetry && (
      <Button variant="secondary" size="sm" onClick={onRetry} leftIcon={<RotateCw className="h-3.5 w-3.5" />}>
        Retry
      </Button>
    )}
  </div>
);

export const EmptyView: React.FC<{
  title: string;
  subtitle?: string;
  action?: React.ReactNode;
}> = ({ title, subtitle, action }) => (
  <div className="flex flex-col items-center justify-center rounded-panel border border-dashed border-line-strong bg-surface px-6 py-12 text-center">
    <Inbox className="h-7 w-7 text-ink-muted" aria-hidden="true" />
    <p className="mt-3 text-sm font-medium text-ink">{title}</p>
    {subtitle && <p className="mt-1 max-w-md text-xs text-ink-secondary">{subtitle}</p>}
    {action && <div className="mt-4">{action}</div>}
  </div>
);

interface ErrorBoundaryState {
  hasError: boolean;
  message: string;
}

export class ErrorBoundary extends React.Component<
  { children: React.ReactNode },
  ErrorBoundaryState
> {
  state: ErrorBoundaryState = { hasError: false, message: "" };

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, message: error.message || "Unexpected rendering error." };
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="mx-auto max-w-xl p-8">
          <ErrorView
            title="Something went wrong"
            message={this.state.message}
            onRetry={() => window.location.reload()}
          />
        </div>
      );
    }
    return this.props.children;
  }
}
