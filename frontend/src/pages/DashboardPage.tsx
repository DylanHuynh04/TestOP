import React from "react";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, RefreshCw } from "lucide-react";
import { Link } from "react-router-dom";
import { EmptyView, ErrorView, Skeleton, SkeletonTable } from "../components/StateViews";
import { StatusBadge } from "../components/StatusBadge";
import { Button } from "../components/ui/Button";
import { api } from "../services/api";

function formatDuration(startedAt: string, finishedAt: string | null): string {
  if (!finishedAt) return "Running…";
  const ms = Math.max(0, new Date(finishedAt).getTime() - new Date(startedAt).getTime());
  if (ms < 1000) return `${ms} ms`;
  return `${(ms / 1000).toFixed(1)} s`;
}

export const DashboardPage: React.FC = () => {
  const summaryQuery = useQuery({
    queryKey: ["dashboard-summary"],
    queryFn: api.getSummary,
  });
  const jobsQuery = useQuery({
    queryKey: ["ingestion-jobs", 5],
    queryFn: () => api.listJobs(5),
  });
  const healthQuery = useQuery({
    queryKey: ["system-health"],
    queryFn: api.getHealth,
    retry: 0,
  });

  const handleRefresh = () => {
    void summaryQuery.refetch();
    void jobsQuery.refetch();
    void healthQuery.refetch();
  };

  if (summaryQuery.isLoading) {
    return (
      <div className="space-y-6">
        <div className="rounded-panel border border-line bg-surface p-5">
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {Array.from({ length: 4 }).map((_, i) => (
              <div key={i} className="space-y-2">
                <Skeleton className="h-3 w-24" />
                <Skeleton className="h-7 w-16" />
              </div>
            ))}
          </div>
        </div>
        <SkeletonTable rows={4} cols={5} />
      </div>
    );
  }

  if (summaryQuery.isError || !summaryQuery.data) {
    return (
      <ErrorView
        title="Backend gateway unreachable"
        message="Could not fetch dashboard metrics from GET /api/v1/dashboard/summary. Start PostgreSQL, FastAPI, and the Node.js gateway, then retry."
        onRetry={handleRefresh}
      />
    );
  }

  const summary = summaryQuery.data;
  const jobs = jobsQuery.data ?? [];
  const successfulJobs = jobs.filter((j) => j.status === "COMPLETED").length;

  const { added, updated, skipped, failed } = summary.counts;
  const syncTotal = added + updated + skipped + failed;
  const pct = (n: number) => (syncTotal > 0 ? Math.round((n / syncTotal) * 100) : 0);

  return (
    <div className="space-y-6">
      {/* Top toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-xs text-ink-secondary">
          {summary.lastJob
            ? `Last sync started ${new Date(summary.lastJob.startedAt).toLocaleString()}`
            : "No synchronization runs recorded yet"}
        </p>
        <div className="flex items-center gap-2">
          <Button
            variant="secondary"
            size="sm"
            onClick={handleRefresh}
            loading={summaryQuery.isFetching || jobsQuery.isFetching}
            leftIcon={<RefreshCw className="h-3.5 w-3.5" />}
          >
            Refresh
          </Button>
          <Link to="/chat">
            <Button size="sm">
              Open AI Chat
              <ArrowRight className="h-3.5 w-3.5" />
            </Button>
          </Link>
        </div>
      </div>

      {/* Hairline metric strip (avoids repetitive card-per-metric grids) */}
      <section
        aria-label="Key metrics"
        className="grid divide-y divide-line overflow-hidden rounded-panel border border-line bg-surface sm:grid-cols-2 sm:divide-x sm:divide-y-0 lg:grid-cols-4"
      >
        <div className="p-5">
          <p className="text-xs font-medium text-ink-secondary">Total articles</p>
          <p className="mt-1.5 text-2xl font-semibold tabular-nums text-ink">
            {summary.totalArticles}
          </p>
          <Link to="/knowledge" className="mt-1 inline-block text-xs text-accent hover:underline">
            Browse articles
          </Link>
        </div>
        <div className="p-5">
          <p className="text-xs font-medium text-ink-secondary">Indexed documents</p>
          <p className="mt-1.5 text-2xl font-semibold tabular-nums text-ink">
            {summary.indexedDocuments}
          </p>
          <p className="mt-1 text-xs text-ink-muted">Status: SYNCED</p>
        </div>
        <div className="p-5">
          <p className="text-xs font-medium text-ink-secondary">Last ingestion status</p>
          <div className="mt-2">
            {summary.lastJob ? (
              <StatusBadge status={summary.lastJob.status} />
            ) : (
              <StatusBadge status="PENDING" labelOverride="Not run" />
            )}
          </div>
          <Link to="/ingestion" className="mt-2 inline-block text-xs text-accent hover:underline">
            Inspect runs
          </Link>
        </div>
        <div className="p-5">
          <p className="text-xs font-medium text-ink-secondary">Successful jobs (recent)</p>
          <p className="mt-1.5 text-2xl font-semibold tabular-nums text-ink">
            {jobsQuery.isError ? "—" : `${successfulJobs} / ${jobs.length}`}
          </p>
          <p className="mt-1 text-xs text-ink-muted">Last 5 executions</p>
        </div>
      </section>

      {/* Two-column operational grid */}
      <div className="grid gap-6 lg:grid-cols-3">
        {/* Recent ingestion activity (2/3 width) */}
        <section className="overflow-hidden rounded-panel border border-line bg-surface lg:col-span-2">
          <div className="flex items-center justify-between border-b border-line px-5 py-3.5">
            <h2 className="text-[15px] font-semibold text-ink">Recent synchronization runs</h2>
            <Link to="/ingestion" className="text-xs font-medium text-accent hover:underline">
              View all
            </Link>
          </div>

          {/* Delta breakdown bar */}
          <div className="border-b border-line px-5 py-4">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
              <span className="font-medium text-ink">Latest run distribution</span>
              <div className="flex flex-wrap gap-3 tabular-nums text-ink-secondary">
                <span>Added: <strong className="text-emerald-800">{added}</strong></span>
                <span>Updated: <strong className="text-sky-800">{updated}</strong></span>
                <span>Skipped: <strong className="text-ink">{skipped}</strong></span>
                <span>Failed: <strong className="text-rose-800">{failed}</strong></span>
              </div>
            </div>
            <div className="mt-2.5 flex h-2 w-full overflow-hidden rounded-full bg-surface-subtle">
              {syncTotal > 0 ? (
                <>
                  <div style={{ width: `${pct(added)}%` }} className="bg-emerald-600" title={`Added: ${added}`} />
                  <div style={{ width: `${pct(updated)}%` }} className="bg-sky-600" title={`Updated: ${updated}`} />
                  <div style={{ width: `${pct(skipped)}%` }} className="bg-slate-400" title={`Skipped: ${skipped}`} />
                  <div style={{ width: `${pct(failed)}%` }} className="bg-rose-600" title={`Failed: ${failed}`} />
                </>
              ) : (
                <div className="w-full bg-surface-subtle" />
              )}
            </div>
          </div>

          {jobs.length === 0 ? (
            <div className="p-5">
              <EmptyView
                title="No ingestion jobs recorded"
                subtitle="Run the daily scraper job or trigger a manual sync from Ingestion Monitor."
                action={
                  <Link to="/ingestion">
                    <Button variant="secondary" size="sm">Go to Ingestion Monitor</Button>
                  </Link>
                }
              />
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-line text-left text-[13px]">
                <thead className="bg-surface-subtle/60 text-xs font-medium text-ink-secondary">
                  <tr>
                    <th className="px-5 py-2.5">Started</th>
                    <th className="px-4 py-2.5">Trigger</th>
                    <th className="px-4 py-2.5">Status</th>
                    <th className="px-4 py-2.5">A / U / S / F</th>
                    <th className="px-5 py-2.5 text-right">Duration</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {jobs.map((job) => (
                    <tr key={job.id} className="hover:bg-surface-subtle/50">
                      <td className="px-5 py-3 tabular-nums text-ink">
                        {new Date(job.startedAt).toLocaleString()}
                      </td>
                      <td className="px-4 py-3 text-xs text-ink-secondary">{job.triggerType}</td>
                      <td className="px-4 py-3">
                        <StatusBadge status={job.status} />
                      </td>
                      <td className="px-4 py-3 font-mono text-xs tabular-nums text-ink-secondary">
                        {job.addedCount}/{job.updatedCount}/{job.skippedCount}/{job.failedCount}
                      </td>
                      <td className="px-5 py-3 text-right tabular-nums text-xs text-ink-muted">
                        {formatDuration(job.startedAt, job.finishedAt)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        {/* Live service health ledger (1/3 width) */}
        <section className="flex flex-col overflow-hidden rounded-panel border border-line bg-surface">
          <div className="flex items-center justify-between border-b border-line px-5 py-3.5">
            <h2 className="text-[15px] font-semibold text-ink">Service health</h2>
            <Link to="/settings" className="text-xs font-medium text-accent hover:underline">
              Diagnostics
            </Link>
          </div>
          {healthQuery.isError ? (
            <div className="p-5">
              <ErrorView
                title="Health check failed"
                message="Could not reach /api/v1/health."
                onRetry={() => void healthQuery.refetch()}
              />
            </div>
          ) : (
            <ul className="divide-y divide-line text-[13px]">
              {Object.entries(healthQuery.data?.services ?? {}).map(([key, info]) => {
                const labelMap: Record<string, string> = {
                  node: "Node.js Gateway",
                  postgres: "PostgreSQL",
                  aiService: "FastAPI AI Service",
                  vectorStore: "Vector Store",
                };
                return (
                  <li key={key} className="flex items-start justify-between gap-3 px-5 py-3.5">
                    <div className="min-w-0">
                      <p className="font-medium text-ink">{labelMap[key] ?? key}</p>
                      {info.detail && (
                        <p className="mt-0.5 truncate text-xs text-ink-muted" title={info.detail}>
                          {info.detail}
                        </p>
                      )}
                    </div>
                    <StatusBadge status={info.status} />
                  </li>
                );
              })}
              {healthQuery.isLoading && (
                <li className="px-5 py-4">
                  <Skeleton className="h-4 w-full" />
                </li>
              )}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
};
