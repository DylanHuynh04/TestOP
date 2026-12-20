# Master Prompts Archive

Tài liệu này lưu trữ các Master Prompt kiến trúc và thiết kế đã định hướng quá trình xây dựng hệ thống **Beacon RAG Stack**.

---

## 1. Master Prompt — Fullstack AI Engineering & Hexagonal Architecture

**Mục tiêu:** Xây dựng hệ thống Fullstack RAG hoàn chỉnh theo **Hexagonal Architecture (Ports & Adapters)** với ranh giới dịch vụ rõ ràng.

- **Stack:**
  - Frontend: React, TypeScript, Vite, Tailwind CSS, TanStack Query, React Router.
  - Gateway (`backend/`): Node.js, TypeScript, Express, Zod (sở hữu schema `app.*`).
  - AI & Ingestion (`ai-service/`): Python 3.11+, FastAPI, SQLAlchemy, Alembic, BeautifulSoup4, Markdownify, Google GenAI SDK / OpenAI SDK (sở hữu schema `ingestion.*`).
  - Infrastructure: PostgreSQL 16, Docker, Docker Compose, Railway Cron, GitHub Actions.
- **Quy tắc kiến trúc:**
  - Tách biệt 5 lớp: `Domain` → `Ports` → `Application` → `Infrastructure` → `Presentation`.
  - Đồng bộ Vector Store 2 pha an toàn: lưu `PENDING` trước, gọi AI API ngoài DB transaction, chỉ đánh dấu `SYNCED` khi index thành công.
  - Triển khai theo 7 giai đoạn tăng tiến (Architecture → Foundation → Scraping → Vector Store & RAG → Node/React Integration → Automation & Docker → Verification & README).

---

## 2. Master Prompt — Product-Ready UI/UX Transformation (Impeccable)

**Mục tiêu:** Chuyển đổi giao diện từ prototype sang SaaS Operations Console đạt chuẩn **Operate Mode**, loại bỏ các mẫu UI AI đại trà (*AI slop*).

- **Tài liệu nguồn:** `PRODUCT.md` (Product Truth) và `DESIGN.md` (Design Tokens).
- **Quyết định thiết kế:**
  - Palette: Warm-neutral canvas (`#F7F8F7`), crisp surface (`#FFFFFF`), carbon ink (`#11181C`), primary pine-teal (`#0F766E`).
  - Typography: `IBM Plex Sans` cho UI và `IBM Plex Mono` chỉ dành cho hash, ID và code block.
  - Từ chối: Gradient tím/xanh, glassmorphism, card lồng trong card, eyebrow text, và dữ liệu giả.
  - Tính năng UI: 5 trang (Dashboard, AI Chat với `MarkdownMessage` + clickable citations, Knowledge Base với `SlideOverDrawer`, Ingestion Monitor, Settings), hỗ trợ keyboard (`Enter`/`Shift+Enter`, `Esc` đóng drawer, `tabIndex={0}` trên bảng), WCAG 2.2 AA contrast và `prefers-reduced-motion`.

---

## 3. Master Prompt — Technical Documentation & Mermaid Diagrams

**Mục tiêu:** Xây dựng bộ tài liệu kỹ thuật đồng bộ 100% với mã nguồn thực tế trong `docs/` và `README.md`.

- **Yêu cầu cốt lõi:**
  - Sơ đồ Mermaid cho Architecture, Data Flow, Ingestion Pipeline, Job Lifecycle (`stateDiagram-v2`), RAG Sequence (`sequenceDiagram`), Database ERD (`erDiagram`), Deployment Topology, và BPMN Swimlane (`flowchart LR`).
  - Đối chiếu chính xác tên class, route, bảng database và biến môi trường thực tế; phân biệt rõ phần đã verify và phần cần cấu hình thủ công.
