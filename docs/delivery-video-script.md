# Delivery Video Script & Engineering Report

Tài liệu này dùng để **quay video bàn giao (Delivery Walkthrough)** và tổng hợp toàn bộ kiến trúc, tính năng, cũng như đối chiếu 1-1 với các yêu cầu của đề bài Take-Home Test.

---

## 1. Giải Đề Bài & Đối Chiếu Tiêu Chí (Rubric Mapping)

| Hạng mục đề bài | Yêu cầu bắt buộc | Giải pháp đã triển khai | Trạng thái |
| --- | --- | --- | --- |
| **1. Scrape → Markdown** | ≥ 30 bài viết, chuyển sang Markdown sạch (giữ heading, relative link, code block; bỏ nav/ads), lưu `<slug>.md`. | `ZendeskScraperAdapter` (`httpx`, phân trang `next_page`, retry `429`/`5xx`) + `BeautifulSoupMarkdownConverter`. Đã cào thực tế **59 bài** (`ZENDESK_MAX_ARTICLES=50` + query `youtube`). | **COMPLETED** |
| **2. AI Assistant & Vector Store** | Upload qua Python API (không kéo-thả UI), giải thích chiến lược chunking, log số file & chunk, giữ nguyên system prompt, test câu *"How do I add a YouTube video?"* kèm `Article URL:`. | Hỗ trợ **Google Gemini `FileSearchStore`** (Free Tier, `gemini-2.0-flash`) và **OpenAI Vector Store** (`static` chunking: `800` tokens, `200` overlap). Đã upload **59/59 bài (`259 chunks`)**, exit `0`. Tích hợp fallback **Gemini 2.5 Flash → Pollinations.ai**. | **COMPLETED** |
| **3. Daily Job & Docker** | Đóng gói `main.py` + `Dockerfile` (`docker run` chạy 1 lần rồi exit `0`), phát hiện delta bằng hash, log `added/updated/skipped`, deploy cron hằng ngày. | Root `Dockerfile` chạy `ai-service/main.py` exit `0`; SHA-256 delta sync (`ContentHash`); cấu hình cron `06:00 UTC` trên GitHub Actions (`.github/workflows/daily-sync.yml`) và Railway (`deployment/railway.toml`). | **COMPLETED** |
| **4. Deliverables & Extra Credit** | Repo tên trung tính (không chứa tên công ty), không hardcode key, `.env.sample`, `README.md` ≤ 1 trang, screenshot. | Repo `TestOP` (nhánh `main`), `.env` được gitignore, `.env.sample` sạch, `README.md` có BPMN Mermaid diagram. **Extra Credit:** Fullstack SaaS Console (React + Node.js Gateway + FastAPI + PostgreSQL). | **COMPLETED** (cần bổ sung screenshot & link cron log sau khi push) |

---

## 2. Kiến Trúc Hexagonal (Ports & Adapters)

Dự án áp dụng **Hexagonal Architecture** cho cả 2 backend service với **Dependency Rule** nghiêm ngặt: phụ thuộc chỉ đi **từ ngoài vào trong**; lớp Domain không import framework, ORM hay AI SDK.

```mermaid
flowchart TD
    PRES["Presentation Layer<br/>(FastAPI Routers / Express Routes + Zod)"]
    INFRA["Infrastructure Layer<br/>(SQLAlchemy, Gemini SDK, OpenAI SDK, Pollinations, Zendesk, BS4)"]
    APP["Application Layer<br/>(IngestArticlesUseCase, AnswerQuestionUseCase, CheckHealthUseCase)"]
    PORTS["Ports / Interfaces<br/>(ArticleRepository, ScraperPort, VectorStorePort, LLMPort)"]
    DOM["Domain Layer<br/>(Article, IngestionJob, ContentHash, Citation, Exceptions)"]

    PRES --> APP
    INFRA --> PORTS
    APP --> PORTS
    APP --> DOM
    PORTS --> DOM
```

### Tách biệt trách nhiệm & Quyền sở hữu dữ liệu
- **`ai-service/` (Python 3.11+, FastAPI):**
  - Sở hữu schema `ingestion.*` (`articles`, `article_versions`, `vector_store_files`, `ingestion_jobs`, `ingestion_logs`) quản lý bằng **Alembic**.
  - Thực hiện scraping, làm sạch HTML → Markdown, tính **SHA-256**, đồng bộ **2 pha an toàn** (chỉ chuyển `SYNCED` khi Vector Store trả về `completed`; nếu lỗi đánh dấu `FAILED` để lần chạy sau tự retry).
- **`backend/` (Node.js, TypeScript, Express, Zod):**
  - API Gateway / BFF cho React, sở hữu schema `app.*` (`conversations`, `messages`).
  - Giao tiếp nội bộ với FastAPI qua header `X-Service-Token`. Không dùng chung bảng ghi với FastAPI.
- **`frontend/` (React, TypeScript, Vite, Tailwind, TanStack Query):**
  - Chỉ gọi `/api/v1/*` qua Node.js Gateway; **tuyệt đối không tiếp xúc** PostgreSQL hay API key.

---

## 3. Các Tính Năng Đã Bàn Giao (Delivered Features)

1. **Fault-Tolerant AI Chain (`provider_factory.py`):**
   - Primary: **Google Gemini `gemini-2.0-flash`** + `FileSearchStore`.
   - Fallback 1: **`gemini-2.5-flash`** (khi `429` / hết quota).
   - Fallback 2: **Pollinations.ai Text API** + `local_retriever.py` (tìm top-3 file `.md` cục bộ để vẫn giữ grounding & `Article URL:`).
   - Fallback 3: **OpenAI `gpt-4o-mini`** (tùy chọn).
2. **Operations Console (5 trang hoàn chỉnh theo `PRODUCT.md` & `DESIGN.md`):**
   - **Dashboard:** KPI tổng quan, thanh phân bổ `Added/Updated/Skipped/Failed`, lịch sử đồng bộ gần nhất, trạng thái health thật của các service.
   - **AI Chat:** Render Markdown an toàn, copy code block, gợi ý câu hỏi, phím tắt `Enter` / `Shift+Enter`, auto-scroll, retry khi lỗi, và **hiển thị clickable `Article URL:` citations**.
   - **Knowledge Base:** Tìm kiếm theo tiêu đề/slug, lọc `SYNCED`/`PENDING`/`FAILED`, sắp xếp, phân trang, và **SlideOverDrawer** xem chi tiết + copy SHA-256.
   - **Ingestion Monitor:** Theo dõi các lần chạy cron/CLI/manual, lọc theo Job ID & trạng thái, xem log chi tiết từng bài, nút **Run Sync Now**.
   - **Settings:** Kiểm tra kết nối Gateway, PostgreSQL, FastAPI, Vector Store và hiển thị cấu hình không nhạy cảm.

---

## 4. Kịch Bản Quay Video Demo (~4–5 phút)

| Thời lượng | Màn hình quay | Nội dung cần nói |
| --- | --- | --- |
| **0:00 – 0:45** | `README.md` (sơ đồ BPMN) & `docs/architecture.md` | Giới thiệu bài toán, kiến trúc Hexagonal (3 lớp dịch vụ React → Node.js → FastAPI, 2 schema DB độc lập, không lộ key ra frontend). |
| **0:45 – 1:45** | Terminal chạy `python main.py` & thư mục `ai-service/data/articles/` | Cho xem các file `<slug>.md` đã chuẩn hóa (giữ heading, link, code block, gắn `Article URL:`), giải thích SHA-256 delta sync và kết quả **59/59 bài (`259 chunks`)** đã index trên Gemini FileSearchStore. |
| **1:45 – 3:00** | Giao diện **Dashboard**, **Knowledge Base**, **Ingestion Monitor** | Trình diễn số liệu thật (59 bài `SYNCED`, job `Completed`), mở drawer xem SHA-256 của 1 bài viết và log chi tiết của 1 job. |
| **3:00 – 4:15** | Giao diện **AI Chat** | Bấm câu *"How do I add a YouTube video?"*, chỉ rõ câu trả lời đúng format (≤ 5 bullet, grounded trong tài liệu, click mở trực tiếp `Article URL:` citations) và giải thích cơ chế Fault-Tolerant Fallback. |
| **4:15 – 4:45** | **Settings**, `Dockerfile`, `.github/workflows/daily-sync.yml` | Cho xem health check trung thực, lệnh `docker run` exit `0`, lịch cron chạy hằng ngày `06:00 UTC` và kết thúc video. |
