import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  BookOpen,
  LayoutDashboard,
  Menu,
  MessageSquare,
  Settings,
  X,
} from "lucide-react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { StatusBadge } from "../components/StatusBadge";
import { api } from "../services/api";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/chat", label: "AI Chat", icon: MessageSquare },
  { to: "/knowledge", label: "Knowledge Base", icon: BookOpen },
  { to: "/ingestion", label: "Ingestion Monitor", icon: Activity },
  { to: "/settings", label: "Settings", icon: Settings },
];

const ROUTE_META: Record<string, { title: string; subtitle: string }> = {
  "/": { title: "Dashboard", subtitle: "Knowledge sync and operational health" },
  "/chat": { title: "AI Chat", subtitle: "Grounded support Q&A with Article URL citations" },
  "/knowledge": { title: "Knowledge Base", subtitle: "Normalized Markdown articles and SHA-256 hashes" },
  "/ingestion": { title: "Ingestion Monitor", subtitle: "Daily delta-sync runs and execution logs" },
  "/settings": { title: "Settings", subtitle: "Service diagnostics and non-sensitive configuration" },
};

const SidebarBrand: React.FC = () => (
  <Link to="/" className="flex items-center gap-2.5 px-4">
    <svg
      width="24"
      height="24"
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden="true"
      className="shrink-0"
    >
      <rect width="24" height="24" rx="6" fill="#0F766E" />
      <path d="M7 9.5h10M7 13h6.5M7 16.5h4" stroke="#FFFFFF" strokeWidth="1.8" strokeLinecap="round" />
    </svg>
    <div className="leading-tight">
      <p className="text-sm font-semibold text-ink">OptiBot Console</p>
      <p className="text-[11px] text-ink-muted">Beacon RAG</p>
    </div>
  </Link>
);

const NavList: React.FC<{ onNavigate?: () => void }> = ({ onNavigate }) => (
  <nav aria-label="Primary navigation" className="space-y-0.5 px-2.5 py-3">
    {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
      <NavLink
        key={to}
        to={to}
        end={end}
        onClick={onNavigate}
        className={({ isActive }) =>
          `flex items-center gap-2.5 rounded-control px-2.5 py-2 text-[13px] font-medium transition-colors duration-150 ${
            isActive
              ? "bg-accent-soft text-accent"
              : "text-ink-secondary hover:bg-surface-subtle hover:text-ink"
          }`
        }
      >
        <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
        <span>{label}</span>
      </NavLink>
    ))}
  </nav>
);

export const DashboardLayout: React.FC = () => {
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const location = useLocation();
  const meta = ROUTE_META[location.pathname] ?? { title: "OptiBot Console", subtitle: "" };

  React.useEffect(() => {
    if (!mobileNavOpen) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") setMobileNavOpen(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [mobileNavOpen]);

  const healthQuery = useQuery({
    queryKey: ["system-health"],
    queryFn: api.getHealth,
    refetchInterval: 60_000,
    retry: 0,
  });

  const systemStatus = healthQuery.isLoading
    ? "PENDING"
    : healthQuery.isError
    ? "error"
    : healthQuery.data?.status ?? "degraded";

  const statusLabel = healthQuery.isLoading
    ? "Checking"
    : healthQuery.isError
    ? "API Offline"
    : healthQuery.data?.status === "ok"
    ? "All Healthy"
    : "Degraded";

  return (
    <div className="flex min-h-screen bg-canvas text-ink">
      {/* Desktop fixed sidebar */}
      <aside className="hidden w-[236px] shrink-0 flex-col border-r border-line bg-surface lg:flex">
        <div className="flex h-14 items-center border-b border-line">
          <SidebarBrand />
        </div>
        <div className="flex-1 overflow-y-auto">
          <NavList />
        </div>
        <div className="border-t border-line px-4 py-3 text-[11px] text-ink-muted">
          Source: <span className="text-ink-secondary">Zendesk Help Center</span>
        </div>
      </aside>

      {/* Mobile / Tablet drawer nav */}
      {mobileNavOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden" role="dialog" aria-modal="true" aria-label="Navigation menu">
          <div
            className="fixed inset-0 bg-ink/25"
            onClick={() => setMobileNavOpen(false)}
            aria-hidden="true"
          />
          <aside className="relative z-10 flex w-[260px] flex-col border-r border-line bg-surface shadow-xl">
            <div className="flex h-14 items-center justify-between border-b border-line pr-2">
              <SidebarBrand />
              <button
                type="button"
                onClick={() => setMobileNavOpen(false)}
                aria-label="Close navigation"
                className="rounded-control p-1.5 text-ink-muted hover:bg-surface-subtle hover:text-ink"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <NavList onNavigate={() => setMobileNavOpen(false)} />
          </aside>
        </div>
      )}

      {/* Main content area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between gap-4 border-b border-line bg-surface px-4 sm:px-6 lg:px-8">
          <div className="flex min-w-0 items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileNavOpen(true)}
              aria-label="Open navigation menu"
              className="rounded-control p-1.5 text-ink-secondary hover:bg-surface-subtle hover:text-ink lg:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="min-w-0">
              <h1 className="truncate text-[15px] font-semibold leading-tight text-ink">
                {meta.title}
              </h1>
              {meta.subtitle && (
                <p className="hidden truncate text-xs text-ink-muted sm:block">{meta.subtitle}</p>
              )}
            </div>
          </div>

          <Link
            to="/settings"
            className="shrink-0 rounded-full focus-visible:outline focus-visible:outline-2 focus-visible:outline-accent"
            title="View live service diagnostics"
          >
            <StatusBadge status={systemStatus} labelOverride={statusLabel} />
          </Link>
        </header>

        <main className="flex-1 px-4 py-6 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-[1200px]">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
};
