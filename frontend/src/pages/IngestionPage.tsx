import React, { useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Play, RefreshCw, Search } from "lucide-react";
import { EmptyView, ErrorView, Skeleton, SkeletonTable } from "../components/StateViews";
import { StatusBadge } from "../components/StatusBadge";
import { Button } from "../components/ui/Button";
import { Input, Select } from "../components/ui/FormControls";
import { SlideOverDrawer } from "../components/ui/SlideOverDrawer";
import { useToast } from "../components/ui/Toast";
import { api } from "../services/api";

function formatDuration(startedAt: string, finishedAt: string | null): string {
  if (!finishedAt) return "Running…";
  const ms = Math.max(0, new Date(finishedAt).getTime() - new Date(startedAt).getTime());
  if (ms < 1000) return `${ms} ms`;
  return `${(ms / 1000).toFixed(1)} s`;
}

export const IngestionPage: React.FC = () => {
  const queryClient = useQueryClient();
  const { notify } = useToast();
  const [statusFilter, setStatusFilter] = useState("");
  const [jobSearch, setJobSearch] = useState("");
  const [selectedJobId, setSelectedJobId] = useState<string | null>(null);

  const jobsQuery = useQuery({
    queryKey: ["ingestion-jobs", 50],
    queryFn: () => api.listJobs(50),
    refetchInterval: 10_000,
  });

  const jobDetailQuery = useQuery({
    queryKey: ["ingestion-job", selectedJobId],
    queryFn: () => api.getJobDetails(selectedJobId!),
    enabled: Boolean(selectedJobId),
  });

  const triggerMutation = useMutation({
    mutationFn: api.triggerIngestion,
    onSuccess: () => {
      notify("success", "Ingestion job queued. History refreshes every 10 seconds.");
      void queryClient.invalidateQueries({ queryKey: ["ingestion-jobs"] });
      void queryClient.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
    onError: () => {
      notify("error", "Failed to trigger ingestion job. Verify backend and AI service are running.");
    },
  });

  const jobs = jobsQuery.data ?? [];
  const filteredJobs = useMemo(() => {
    return jobs.filter((job) => {
      if (statusFilter && job.status !== statusFilter) return false;
      if (jobSearch.trim() && !job.id.toLowerCase().includes(jobSearch.trim().toLowerCase())) {
        return false;
      }
      return true;
    });
  }, [jobs, statusFilter, jobSearch]);

  const totals = useMemo(() => {
    return jobs.reduce(
      (acc, job) => {
        if (job.status === "COMPLETED") acc.succeeded += 1;
        if (job.status === "FAILED" || job.status === "PARTIAL_FAILED") acc.failed += 1;
        acc.added += job.addedCount;
        acc.updated += job.updatedCount;
        acc.skipped += job.skippedCount;
        return acc;
      },
      { succeeded: 0, failed: 0, added: 0, updated: 0, skipped: 0 }
    );
  }, [jobs]);

  return (
    <div className="space-y-5">
      {/* Top metric strip */}
      <section
        aria-label="Ingestion totals"
        className="grid divide-y divide-line overflow-hidden rounded-panel border border-line bg-surface sm:grid-cols-3 sm:divide-x sm:divide-y-0 lg:grid-cols-6"
      >
        {[
          { label: "Total jobs", value: jobs.length, cls: "text-ink" },
          { label: "Completed", value: totals.succeeded, cls: "text-emerald-800" },
          { label: "With failures", value: totals.failed, cls: "text-rose-800" },
          { label: "Added", value: totals.added, cls: "text-emerald-800" },
          { label: "Updated", value: totals.updated, cls: "text-sky-800" },
          { label: "Skipped", value: totals.skipped, cls: "text-ink-secondary" },
        ].map((item) => (
          <div key={item.label} className="px-4 py-3.5">
            <p className="text-[11px] font-medium text-ink-secondary">{item.label}</p>
            <p className={`mt-1 text-xl font-semibold tabular-nums ${item.cls}`}>
              {jobsQuery.isLoading ? "—" : item.value}
            </p>
          </div>
        ))}
      </section>

      {/* Toolbar */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-1 flex-col gap-2.5 sm:flex-row sm:items-center">
          <div className="w-full sm:max-w-xs">
            <Input
              aria-label="Filter by job ID"
              value={jobSearch}
              onChange={(e) => setJobSearch(e.target.value)}
              placeholder="Filter by job ID…"
              leftIcon={<Search className="h-4 w-4" />}
            />
          </div>
          <Select
            aria-label="Filter by job status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
          >
            <option value="">All statuses</option>
            <option value="COMPLETED">Completed</option>
            <option value="RUNNING">Running</option>
            <option value="PARTIAL_FAILED">Partial failure</option>
            <option value="FAILED">Failed</option>
          </Select>
        </div>

        <div className="flex items-center gap-2">
          <Button
            variant="secondary"
            size="sm"
            onClick={() => void jobsQuery.refetch()}
            loading={jobsQuery.isFetching}
            leftIcon={<RefreshCw className="h-3.5 w-3.5" />}
          >
            Refresh
          </Button>
          <Button
            size="sm"
            onClick={() => triggerMutation.mutate()}
            loading={triggerMutation.isPending}
            leftIcon={<Play className="h-3.5 w-3.5" />}
          >
            Run Sync Now
          </Button>
        </div>
      </div>

      {/* Jobs table */}
      {jobsQuery.isLoading ? (
        <SkeletonTable rows={5} cols={7} />
      ) : jobsQuery.isError ? (
        <ErrorView
          title="Could not fetch ingestion history"
          message="Verify that PostgreSQL and the FastAPI AI service are online."
          onRetry={() => void jobsQuery.refetch()}
        />
      ) : filteredJobs.length === 0 ? (
        <EmptyView
          title="No ingestion jobs found"
          subtitle={
            statusFilter || jobSearch
              ? "Clear filters to inspect all recorded runs."
              : "Click Run Sync Now to start a delta synchronization job."
          }
        />
      ) : (
        <div className="overflow-hidden rounded-panel border border-line bg-surface">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-line text-left text-[13px]">
              <thead className="bg-surface-subtle/60 text-xs font-medium text-ink-secondary">
                <tr>
                  <th className="px-5 py-2.5">Job ID</th>
                  <th className="px-4 py-2.5">Started</th>
                  <th className="px-4 py-2.5">Duration</th>
                  <th className="px-4 py-2.5">Trigger</th>
                  <th className="px-4 py-2.5">Status</th>
                  <th className="px-4 py-2.5">A / U / S / F</th>
                  <th className="px-5 py-2.5 text-right">Chunks</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {filteredJobs.map((job) => (
                  <tr
                    key={job.id}
                    tabIndex={0}
                    onClick={() => setSelectedJobId(job.id)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        setSelectedJobId(job.id);
                      }
                    }}
                    className={`cursor-pointer transition-colors hover:bg-surface-subtle/60 focus-visible:bg-accent-soft/40 focus-visible:outline-none ${
                      selectedJobId === job.id ? "bg-accent-soft/50" : ""
                    }`}
                  >
                    <td className="px-5 py-3 font-mono text-xs text-ink">
                      {job.id.slice(0, 8)}…
                    </td>
                    <td className="px-4 py-3 tabular-nums text-xs text-ink-secondary">
                      {new Date(job.startedAt).toLocaleString()}
                    </td>
                    <td className="px-4 py-3 tabular-nums text-xs text-ink-muted">
                      {formatDuration(job.startedAt, job.finishedAt)}
                    </td>
                    <td className="px-4 py-3 text-xs text-ink-secondary">{job.triggerType}</td>
                    <td className="px-4 py-3">
                      <StatusBadge status={job.status} />
                    </td>
                    <td className="px-4 py-3 font-mono text-xs tabular-nums text-ink-secondary">
                      {job.addedCount}/{job.updatedCount}/{job.skippedCount}/{job.failedCount}
                    </td>
                    <td className="px-5 py-3 text-right tabular-nums text-xs text-ink">
                      {job.totalChunksEmbedded}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Job details drawer */}
      <SlideOverDrawer
        open={Boolean(selectedJobId)}
        onClose={() => setSelectedJobId(null)}
        title="Execution logs"
        subtitle={selectedJobId ?? undefined}
        widthClass="max-w-xl"
      >
        {jobDetailQuery.isLoading ? (
          <div className="space-y-3">
            <Skeleton className="h-16 w-full" />
            <Skeleton className="h-10 w-full" />
            <Skeleton className="h-10 w-full" />
          </div>
        ) : jobDetailQuery.isError || !jobDetailQuery.data ? (
          <ErrorView
            title="Could not load job details"
            message="Failed to retrieve execution logs for this run."
            onRetry={() => void jobDetailQuery.refetch()}
          />
        ) : (
          <div className="space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <StatusBadge status={jobDetailQuery.data.job.status} />
              <span className="text-xs tabular-nums text-ink-muted">
                Duration:{" "}
                {formatDuration(
                  jobDetailQuery.data.job.startedAt,
                  jobDetailQuery.data.job.finishedAt
                )}
              </span>
            </div>

            {jobDetailQuery.data.job.errorSummary && (
              <div className="rounded-panel border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-800">
                {jobDetailQuery.data.job.errorSummary}
              </div>
            )}

            <dl className="grid grid-cols-4 divide-x divide-line rounded-panel border border-line bg-surface-subtle/40 text-center text-xs">
              <div className="p-2.5">
                <dt className="text-ink-muted">Added</dt>
                <dd className="mt-0.5 font-semibold tabular-nums text-emerald-800">
                  {jobDetailQuery.data.job.addedCount}
                </dd>
              </div>
              <div className="p-2.5">
                <dt className="text-ink-muted">Updated</dt>
                <dd className="mt-0.5 font-semibold tabular-nums text-sky-800">
                  {jobDetailQuery.data.job.updatedCount}
                </dd>
              </div>
              <div className="p-2.5">
                <dt className="text-ink-muted">Skipped</dt>
                <dd className="mt-0.5 font-semibold tabular-nums text-ink">
                  {jobDetailQuery.data.job.skippedCount}
                </dd>
              </div>
              <div className="p-2.5">
                <dt className="text-ink-muted">Failed</dt>
                <dd className="mt-0.5 font-semibold tabular-nums text-rose-800">
                  {jobDetailQuery.data.job.failedCount}
                </dd>
              </div>
            </dl>

            <div>
              <h3 className="mb-2 text-xs font-semibold text-ink-secondary">
                Per-article log entries ({jobDetailQuery.data.logs.length})
              </h3>
              {jobDetailQuery.data.logs.length === 0 ? (
                <p className="text-xs text-ink-muted">No log entries recorded for this job.</p>
              ) : (
                <ul className="divide-y divide-line overflow-hidden rounded-panel border border-line bg-surface">
                  {jobDetailQuery.data.logs.map((log) => (
                    <li key={log.id} className="flex items-start justify-between gap-3 px-3.5 py-2.5 text-xs">
                      <div className="flex min-w-0 items-start gap-2">
                        <StatusBadge status={log.action} />
                        <span className="break-words text-ink">{log.message}</span>
                      </div>
                      <span className="shrink-0 tabular-nums text-[11px] text-ink-muted">
                        {new Date(log.createdAt).toLocaleTimeString()}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        )}
      </SlideOverDrawer>
    </div>
  );
};
