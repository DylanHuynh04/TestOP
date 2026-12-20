# Design System — OptiBot Console (Beacon RAG)

<!-- Mode: Operate -->

## Visual World & Identity

An **editorial operations console** inspired by calm developer/documentation tools: warm-neutral paper canvas (`#F7F8F7`), crisp white hairline surfaces (`#FFFFFF`), deep carbon ink (`#11181C`), and a restrained **deep pine-teal primary (`#0F766E`)** for purposeful actions, active navigation, and citation links.

### Explicitly Refused Patterns
- Purple/blue gradient headers, gradient text, or decorative glowing halos.
- Glassmorphism, heavy drop shadows, or nested cards inside cards.
- Repetitive icon+heading+text KPI card grids; use clean hairline metric strips and structured tables instead.
- Eyebrow/kicker labels above headings.
- Fake green statuses when services are unconfigured, unreachable, or degraded.

## Color Tokens (CSS Custom Properties)

| Token | Value | Usage |
| --- | --- | --- |
| `--color-bg` | `#F7F8F7` | App canvas background |
| `--color-surface` | `#FFFFFF` | Primary panels, tables, sidebar, header |
| `--color-surface-subtle` | `#F1F3F2` | Hover rows, user-independent callouts, code blocks |
| `--color-border` | `#E1E5E3` | Structural hairlines (1px) |
| `--color-border-strong` | `#C8D0CC` | Inputs, focus framing, table dividers |
| `--color-text` | `#11181C` | Primary ink (17.2:1 on white) |
| `--color-text-secondary` | `#4F5B57` | Secondary prose, table metadata (6.9:1 on white) |
| `--color-text-muted` | `#68736F` | Placeholders, timestamps (4.8:1 on white) |
| `--color-primary` | `#0F766E` | Primary buttons, active nav accent, links |
| `--color-primary-hover` | `#115E59` | Hover state for primary actions |
| `--color-primary-soft` | `#EDF7F6` | Active nav background, subtle selected state |
| `--color-success` | `#15803D` / `#ECFDF3` | Verified `ok`, `SYNCED`, `COMPLETED`, `ADDED` |
| `--color-warning` | `#B45309` / `#FFFBEB` | `degraded`, `PENDING`, `PARTIAL_FAILED`, `unconfigured` |
| `--color-error` | `#B91C1C` / `#FEF2F2` | `error`, `FAILED` |
| `--color-info` | `#0369A1` / `#F0F9FF` | `UPDATED`, `RUNNING`, informational banners |

## Typography

- **UI Sans:** `"IBM Plex Sans"`, `ui-sans-serif`, `system-ui`, `sans-serif`
- **Data / Code / Hashes / IDs:** `"IBM Plex Mono"`, `ui-monospace`, `monospace` (strictly for SHA-256 hashes, Job/Article IDs, and code blocks — never as decoration)
- **Scale:**
  - Page title (`h1`): `1.5rem` (`24px`), `600`, `-0.02em` tracking
  - Section title (`h2`): `0.9375rem` (`15px`), `600`
  - Body: `0.875rem` (`14px`), `1.55` line-height, max measure `68ch` in chat/prose
  - Small / Table metadata: `0.8125rem` (`13px`)
  - Compact label / Table header: `0.75rem` (`12px`), `500`
  - Metric numerals: `1.5rem`–`1.75rem`, `600`, `tabular-nums`

## Layout & Spacing

- **Sidebar width (desktop):** `236px` fixed, hairline right border.
- **Top header height:** `56px` sticky, displays current page title, breadcrumb/context, and real live service status indicator.
- **Content max-width:** `1200px` centered with `24px`–`32px` padding (`16px` on mobile).
- **Border radius:** `8px` for panels/tables/drawers, `6px` for buttons/inputs, `9999px` only for compact status indicators.
- **Breakpoints:** Mobile `<768px` (slide-over nav drawer, single-column stacking, card-like table overflow), Tablet `768px–1023px` (collapsible drawer nav), Desktop `≥1024px` (fixed sidebar).

## Core Reusable Components (`frontend/src/components/ui/`)

- `Button` (`primary`, `secondary`, `ghost`, `danger`, `sm`/`md`)
- `Input` & `Select` (labeled, accessible, clear focus ring)
- `StatusBadge` (subtle dot + tinted surface + accessible contrast, never noisy pills)
- `StateViews` (`SkeletonTable`, `SkeletonStrip`, `EmptyState`, `ErrorState`, `ErrorBoundary`)
- `SlideOverDrawer` (accessible keyboard `Esc`-closable detail panel for Article / Job inspection & mobile nav)
- `ToastProvider` & `useToast` (ephemeral operational notifications for sync triggers, copy actions, errors)
- `MarkdownMessage` (safe React Markdown renderer for AI Chat: headings, lists, inline code, fenced code blocks, clickable links)
- `Pagination` (accessible Previous/Next with range summary)

## Motion & Browser Surface

- Restrained transitions (`150ms cubic-bezier(0.22, 1, 0.36, 1)`) for drawers, hovers, and focus rings; respects `prefers-reduced-motion: reduce`.
- Custom themed `::selection`, `caret-color`, subtle scrollbars, and visible `:focus-visible` ring (`2px solid #0F766E`, offset `2px`).

