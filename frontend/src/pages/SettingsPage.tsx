import React from "react";
import { useQuery } from "@tanstack/react-query";
import { RefreshCw } from "lucide-react";
import { ErrorView, Skeleton } from "../components/StateViews";
import { StatusBadge } from "../components/StatusBadge";
import { Button } from "../components/ui/Button";
import { api } from "../services/api";

const SERVICE_LABELS: Record<string, { name: string; role: string }> = {
  node: { name: "Node.js API Gateway", role: "BFF, validation, chat persistence (app.*)" },
  postgres: { name: "PostgreSQL", role: "Relational store (schemas: app, ingestion)" },
  aiService: { name: "FastAPI AI Service", role: "Scraping, Markdown, delta sync, RAG" },
  vectorStore: { name: "Vector Store", role: "Hosted file_search retrieval index (Gemini / OpenAI)" },
};

export const SettingsPage: React.FC = () => {
  const healthQuery = useQuery({
    queryKey: ["system-health"],
    queryFn: api.getHealth,
    retry: 0,
  });

  const summaryQuery = useQuery({
    queryKey: ["dashboard-summary"],
    queryFn: api.getSummary,
    retry: 0,
  });

  const handleRecheck = () => {
    void healthQuery.refetch();
    void summaryQuery.refetch();
  };

  const vsMeta = healthQuery.data?.services?.vectorStore?.meta as
    | { id?: string | null; openaiKeyConfigured?: boolean }
    | undefined;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-xs text-ink-secondary">
          Live operational diagnostics. Secrets, API keys, and passwords are never exposed to the browser.
        </p>
        <Button
          variant="secondary"
          size="sm"
          onClick={handleRecheck}
          loading={healthQuery.isFetching || summaryQuery.isFetching}
          leftIcon={<RefreshCw className="h-3.5 w-3.5" />}
        >
          Recheck health
        </Button>
      </div>

      {/* Service Connections */}
      <section className="overflow-hidden rounded-panel border border-line bg-surface">
        <div className="border-b border-line px-5 py-3.5">
          <h2 className="text-[15px] font-semibold text-ink">Service connections</h2>
        </div>

        {healthQuery.isLoading ? (
          <div className="space-y-3 p-5">
            <Skeleton className="h-10 w-full" />
            <Skeleton className="h-10 w-full" />
            <Skeleton className="h-10 w-full" />
          </div>
        ) : healthQuery.isError || !healthQuery.data ? (
          <div className="p-5">
            <ErrorView
              title="Gateway health check unreachable"
              message="Could not connect to GET /api/v1/health. Ensure the Node.js backend is running on port 4000."
              onRetry={handleRecheck}
            />
          </div>
        ) : (
          <ul className="divide-y divide-line">
            {Object.entries(healthQuery.data.services).map(([key, info]) => {
              const meta = SERVICE_LABELS[key] ?? { name: key, role: "" };
              return (
                <li
                  key={key}
                  className="flex flex-col gap-2 px-5 py-4 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-ink">{meta.name}</p>
                    {meta.role && <p className="text-xs text-ink-secondary">{meta.role}</p>}
                    {info.detail && (
                      <p className="mt-1 break-words font-mono text-[11px] text-rose-700">
                        {info.detail}
                      </p>
                    )}
                  </div>
                  <div className="shrink-0">
                    <StatusBadge status={info.status} />
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </section>

      {/* Non-sensitive configuration summary */}
      <div className="grid gap-6 lg:grid-cols-2">
        <section className="overflow-hidden rounded-panel border border-line bg-surface">
          <div className="border-b border-line px-5 py-3.5">
            <h2 className="text-[15px] font-semibold text-ink">AI & Vector Store</h2>
          </div>
          <dl className="divide-y divide-line text-[13px]">
            <div className="flex items-center justify-between gap-4 px-5 py-3">
              <dt className="text-ink-secondary">Vector Store ID</dt>
              <dd className="font-mono text-xs text-ink">
                {vsMeta?.id ? vsMeta.id : "Not configured"}
              </dd>
            </div>
            <div className="flex items-center justify-between gap-4 px-5 py-3">
              <dt className="text-ink-secondary">OpenAI API key present</dt>
              <dd>
                <StatusBadge
                  status={
                    healthQuery.isError
                      ? "error"
                      : vsMeta?.openaiKeyConfigured
                      ? "ok"
                      : "unconfigured"
                  }
                  labelOverride={
                    healthQuery.isError
                      ? "Unknown"
                      : vsMeta?.openaiKeyConfigured
                      ? "Configured"
                      : "Missing"
                  }
                />
              </dd>
            </div>
            <div className="flex items-center justify-between gap-4 px-5 py-3">
              <dt className="text-ink-secondary">Chunking strategy</dt>
              <dd className="font-mono text-xs text-ink">static (800 / 200 overlap)</dd>
            </div>
          </dl>
        </section>

        <section className="overflow-hidden rounded-panel border border-line bg-surface">
          <div className="border-b border-line px-5 py-3.5">
            <h2 className="text-[15px] font-semibold text-ink">Knowledge & diagnostics</h2>
          </div>
          <dl className="divide-y divide-line text-[13px]">
            <div className="flex items-center justify-between gap-4 px-5 py-3">
              <dt className="text-ink-secondary">Indexed documents</dt>
              <dd className="font-medium tabular-nums text-ink">
                {summaryQuery.data ? summaryQuery.data.indexedDocuments : "—"}
              </dd>
            </div>
            <div className="flex items-center justify-between gap-4 px-5 py-3">
              <dt className="text-ink-secondary">Last synchronization</dt>
              <dd className="tabular-nums text-xs text-ink">
                {summaryQuery.data?.lastJob
                  ? new Date(summaryQuery.data.lastJob.startedAt).toLocaleString()
                  : "Never"}
              </dd>
            </div>
            <div className="flex items-center justify-between gap-4 px-5 py-3">
              <dt className="text-ink-secondary">Last checked</dt>
              <dd className="tabular-nums text-xs text-ink">
                {healthQuery.data?.timestamp
                  ? new Date(healthQuery.data.timestamp).toLocaleTimeString()
                  : "—"}
              </dd>
            </div>
          </dl>
        </section>
      </div>
    </div>
  );
};
