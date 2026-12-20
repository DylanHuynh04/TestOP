import React, { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Check, Copy, ExternalLink, RefreshCw, Search } from "lucide-react";
import { EmptyView, ErrorView, SkeletonTable } from "../components/StateViews";
import { StatusBadge } from "../components/StatusBadge";
import { Button } from "../components/ui/Button";
import { Input, Select } from "../components/ui/FormControls";
import { Pagination } from "../components/ui/Pagination";
import { SlideOverDrawer } from "../components/ui/SlideOverDrawer";
import { useToast } from "../components/ui/Toast";
import { api } from "../services/api";
import type { Article } from "../types/api";

const PAGE_SIZE = 20;

export const KnowledgePage: React.FC = () => {
  const { notify } = useToast();
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [sortBy, setSortBy] = useState<"updated_desc" | "title_asc" | "title_desc">("updated_desc");
  const [page, setPage] = useState(1);
  const [selectedArticle, setSelectedArticle] = useState<Article | null>(null);
  const [copiedHash, setCopiedHash] = useState(false);

  const query = useQuery({
    queryKey: ["articles", search, statusFilter, page],
    queryFn: () =>
      api.listArticles({
        q: search.trim() || undefined,
        status: statusFilter || undefined,
        page,
        pageSize: PAGE_SIZE,
      }),
  });

  const sortedItems = useMemo(() => {
    const items = [...(query.data?.items ?? [])];
    if (sortBy === "title_asc") {
      items.sort((a, b) => a.title.localeCompare(b.title));
    } else if (sortBy === "title_desc") {
      items.sort((a, b) => b.title.localeCompare(a.title));
    } else {
      items.sort((a, b) => new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime());
    }
    return items;
  }, [query.data?.items, sortBy]);

  const handleCopyHash = async (hash: string) => {
    await navigator.clipboard?.writeText(hash).catch(() => undefined);
    setCopiedHash(true);
    notify("success", "SHA-256 hash copied to clipboard.");
    window.setTimeout(() => setCopiedHash(false), 1800);
  };

  return (
    <div className="space-y-4">
      {/* Filter toolbar */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-1 flex-col gap-2.5 sm:flex-row sm:items-center">
          <div className="w-full sm:max-w-sm">
            <Input
              aria-label="Search articles by title or slug"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              placeholder="Search title or slug…"
              leftIcon={<Search className="h-4 w-4" />}
            />
          </div>
          <Select
            aria-label="Filter by synchronization status"
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setPage(1);
            }}
          >
            <option value="">All statuses</option>
            <option value="SYNCED">Synced</option>
            <option value="PENDING">Pending</option>
            <option value="FAILED">Failed</option>
          </Select>
          <Select
            aria-label="Sort articles"
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as typeof sortBy)}
          >
            <option value="updated_desc">Newest updated</option>
            <option value="title_asc">Title A–Z</option>
            <option value="title_desc">Title Z–A</option>
          </Select>
        </div>
        <Button
          variant="secondary"
          size="sm"
          onClick={() => void query.refetch()}
          loading={query.isFetching}
          leftIcon={<RefreshCw className="h-3.5 w-3.5" />}
        >
          Refresh
        </Button>
      </div>

      {/* Table content */}
      {query.isLoading ? (
        <SkeletonTable rows={6} cols={5} />
      ) : query.isError ? (
        <ErrorView
          title="Could not load knowledge base"
          message="Verify that PostgreSQL and the FastAPI AI service are reachable via the Node.js gateway."
          onRetry={() => void query.refetch()}
        />
      ) : sortedItems.length === 0 ? (
        <EmptyView
          title="No matching articles"
          subtitle={
            search || statusFilter
              ? "Try clearing your search or status filter."
              : "No articles have been ingested into PostgreSQL yet. Run the sync job from Ingestion Monitor."
          }
          action={
            (search || statusFilter) && (
              <Button
                variant="secondary"
                size="sm"
                onClick={() => {
                  setSearch("");
                  setStatusFilter("");
                  setPage(1);
                }}
              >
                Clear filters
              </Button>
            )
          }
        />
      ) : (
        <div className="overflow-hidden rounded-panel border border-line bg-surface">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-line text-left text-[13px]">
              <thead className="bg-surface-subtle/60 text-xs font-medium text-ink-secondary">
                <tr>
                  <th className="px-5 py-2.5">Article</th>
                  <th className="px-4 py-2.5">Status</th>
                  <th className="px-4 py-2.5">SHA-256</th>
                  <th className="px-4 py-2.5">Updated</th>
                  <th className="px-5 py-2.5 text-right">Source</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {sortedItems.map((article) => (
                  <tr
                    key={article.id}
                    tabIndex={0}
                    onClick={() => setSelectedArticle(article)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        setSelectedArticle(article);
                      }
                    }}
                    className="cursor-pointer transition-colors hover:bg-surface-subtle/60 focus-visible:bg-accent-soft/40 focus-visible:outline-none"
                  >
                    <td className="px-5 py-3">
                      <p className="font-medium text-ink">{article.title}</p>
                      <p className="mt-0.5 font-mono text-[11px] text-ink-muted">
                        #{article.externalId} · {article.locale}
                      </p>
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge status={article.syncStatus} />
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-ink-secondary">
                      {article.currentSha256.slice(0, 12)}…
                    </td>
                    <td className="px-4 py-3 tabular-nums text-xs text-ink-secondary">
                      {new Date(article.updatedAt).toLocaleString()}
                    </td>
                    <td className="px-5 py-3 text-right">
                      <a
                        href={article.sourceUrl}
                        target="_blank"
                        rel="noreferrer"
                        onClick={(e) => e.stopPropagation()}
                        className="inline-flex items-center gap-1 text-xs font-medium text-accent hover:underline"
                      >
                        Open
                        <ExternalLink className="h-3 w-3" />
                      </a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pagination
            page={query.data?.page ?? page}
            pageSize={query.data?.pageSize ?? PAGE_SIZE}
            total={query.data?.total ?? 0}
            onPageChange={setPage}
          />
        </div>
      )}

      {/* Article detail slide-over drawer */}
      <SlideOverDrawer
        open={Boolean(selectedArticle)}
        onClose={() => setSelectedArticle(null)}
        title={selectedArticle?.title ?? "Article details"}
        subtitle={selectedArticle ? `Zendesk ID #${selectedArticle.externalId}` : undefined}
      >
        {selectedArticle && (
          <div className="space-y-5 text-sm">
            <div className="flex items-center justify-between">
              <StatusBadge status={selectedArticle.syncStatus} />
              <a
                href={selectedArticle.sourceUrl}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 text-xs font-medium text-accent hover:underline"
              >
                Open original article
                <ExternalLink className="h-3.5 w-3.5" />
              </a>
            </div>

            <dl className="divide-y divide-line rounded-panel border border-line bg-surface-subtle/40 text-xs">
              <div className="flex justify-between gap-4 px-4 py-2.5">
                <dt className="text-ink-secondary">Slug</dt>
                <dd className="break-all text-right font-mono text-ink">{selectedArticle.slug}</dd>
              </div>
              <div className="flex justify-between gap-4 px-4 py-2.5">
                <dt className="text-ink-secondary">Locale</dt>
                <dd className="text-ink">{selectedArticle.locale}</dd>
              </div>
              <div className="flex justify-between gap-4 px-4 py-2.5">
                <dt className="text-ink-secondary">Source updated</dt>
                <dd className="tabular-nums text-ink">
                  {selectedArticle.sourceUpdatedAt
                    ? new Date(selectedArticle.sourceUpdatedAt).toLocaleString()
                    : "Not reported"}
                </dd>
              </div>
              <div className="flex justify-between gap-4 px-4 py-2.5">
                <dt className="text-ink-secondary">Last synced / checked</dt>
                <dd className="tabular-nums text-ink">
                  {new Date(selectedArticle.updatedAt).toLocaleString()}
                </dd>
              </div>
            </dl>

            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-ink-secondary">Content SHA-256</span>
                <button
                  type="button"
                  onClick={() => void handleCopyHash(selectedArticle.currentSha256)}
                  className="inline-flex items-center gap-1 text-xs text-accent hover:underline"
                >
                  {copiedHash ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
                  {copiedHash ? "Copied" : "Copy hash"}
                </button>
              </div>
              <p className="break-all rounded-control border border-line bg-surface-subtle p-2.5 font-mono text-[11px] text-ink">
                {selectedArticle.currentSha256}
              </p>
            </div>

            <div className="rounded-panel border border-line bg-surface-subtle/40 p-4 text-xs text-ink-secondary">
              <p className="font-medium text-ink">Markdown preview unavailable</p>
              <p className="mt-1 leading-relaxed">
                The current API (<code className="font-mono">GET /api/v1/knowledge/articles</code>) returns metadata only.
                Use the link above to inspect the published Help Center article, or add a{" "}
                <code className="font-mono">GET /articles/:id</code> endpoint to stream stored Markdown versions.
              </p>
            </div>
          </div>
        )}
      </SlideOverDrawer>
    </div>
  );
};
