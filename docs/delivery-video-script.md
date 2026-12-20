# Delivery Video Script & Engineering Report (Bilingual EN / VI)

Tài liệu này dùng để **quay video bàn giao (Delivery Walkthrough)** và tổng hợp toàn bộ kiến trúc, tính năng, cũng như đối chiếu 1-1 với các yêu cầu của đề bài Take-Home Test.

---

## 1. Giải Đề Bài & Đối Chiếu Tiêu Chí (Rubric Mapping)

| Hạng mục đề bài | Yêu cầu bắt buộc | Giải pháp đã triển khai | Trạng thái |
| --- | --- | --- | --- |
| **1. Scrape → Markdown** | ≥ 30 bài viết, chuyển sang Markdown sạch (giữ heading, relative link, code block; bỏ nav/ads), lưu `<slug>.md`. | `ZendeskScraperAdapter` (`httpx`, phân trang `next_page`, retry `429`/`5xx`) + `BeautifulSoupMarkdownConverter`. Đã cào thực tế **59 bài** (`ZENDESK_MAX_ARTICLES=50` + query `youtube`). | **COMPLETED** |
| **2. AI Assistant & Vector Store** | Upload qua Python API (không kéo-thả UI), giải thích chiến lược chunking, log số file & chunk, giữ nguyên system prompt, test câu *"How do I add a YouTube video?"* kèm `Article URL:`. | Hỗ trợ **Google Gemini `FileSearchStore`** (Free Tier, `gemini-2.0-flash`) và **OpenAI Vector Store** (`static` chunking: `800` tokens, `200` overlap). Đã upload **59/59 bài (`259 chunks`)**, exit `0`. Tích hợp fallback **Gemini 2.5 Flash → Pollinations.ai**. | **COMPLETED** |
| **3. Daily Job & Docker** | Đóng gói `main.py` + `Dockerfile` (`docker run` chạy 1 lần rồi exit `0`), phát hiện delta bằng hash, log `added/updated/skipped`, deploy cron hằng ngày. | Root `Dockerfile` chạy `ai-service/main.py` exit `0`; SHA-256 delta sync (`ContentHash`); cấu hình cron `06:00 UTC` trên GitHub Actions (`.github/workflows/daily-sync.yml`) và Railway (`deployment/railway.toml`). | **COMPLETED** |
| **4. Deliverables & Extra Credit** | Repo tên trung tính (không chứa tên công ty), không hardcode key, `.env.sample`, `README.md` ≤ 1 trang, screenshot. | Repo `TestOP` (nhánh `main`), `.env` được gitignore, `.env.sample` sạch, `README.md` có BPMN Mermaid diagram. **Extra Credit:** Fullstack SaaS Console (React + Node.js Gateway + FastAPI + PostgreSQL). | **COMPLETED** |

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

---

## 3. Kịch Bản Quay Video Song Ngữ (Bilingual Spoken Script — ~4–5 mins)

### Scene 1 (0:00 – 0:45) — Overview & Hexagonal Architecture
- **Screen:** Open `README.md` (BPMN Mermaid diagram) and `docs/architecture.md`.
- **English:**
  > "Hi everyone, today I'm walking through my Fullstack RAG Support Assistant built with Hexagonal Architecture. The system has three decoupled services: a React + Tailwind operations console, a Node.js TypeScript API Gateway owning the `app.*` PostgreSQL schema, and a Python FastAPI AI & Ingestion service owning the `ingestion.*` schema. Because all external integrations sit behind strict Ports and Adapters, the frontend never touches API keys or the database directly, and we can swap AI providers without touching business logic."
- **Tiếng Việt:**
  > "Chào mọi người, hôm nay mình sẽ demo trợ lý AI hỗ trợ khách hàng xây dựng theo kiến trúc Hexagonal (Ports & Adapters). Hệ thống tách làm 3 service độc lập: giao diện React + Tailwind, Node.js Gateway sở hữu schema `app.*`, và Python FastAPI phụ trách cào dữ liệu, xử lý Markdown và RAG trên schema `ingestion.*`. Nhờ tách bạch các Port và Adapter, React không bao giờ chạm trực tiếp vào database hay API key, và mình có thể đổi AI provider mà không cần sửa logic nghiệp vụ."

---

### Scene 2 (0:45 – 1:45) — Scraping, Markdown Normalization & Programmatic Vector Upload
- **Screen:** Show `ai-service/data/articles/` (`.md` files) and the `main.py` output (`59/59`, `259 chunks`).
- **English:**
  > "First, let's look at the ingestion pipeline. Using the Zendesk Help Center API, the scraper pulls 59 real articles—including targeted YouTube guides—strips navigation, scripts, and ads with BeautifulSoup, and converts them to clean Markdown while preserving headings, relative links, and code blocks. Each file embeds its canonical `Article URL:` at the top and computes a SHA-256 content hash for idempotent delta sync. In my latest run, `main.py` programmatically uploaded and indexed all 59 articles—259 chunks total—into Google Gemini's `FileSearchStore` via API with zero failures."
- **Tiếng Việt:**
  > "Đầu tiên là luồng thu thập dữ liệu. Scraper lấy 59 bài viết thật qua Zendesk Help Center API (bao gồm cả các bài hướng dẫn YouTube), dùng BeautifulSoup loại bỏ thanh điều hướng, script và quảng cáo, rồi chuẩn hóa sang Markdown sạch — giữ nguyên heading, relative link và code block. Mỗi file đều gắn `Article URL:` ở đầu và tính mã băm SHA-256 để đồng bộ delta. Ở lần chạy vừa rồi, `main.py` đã upload và index tự động qua API toàn bộ 59 bài — tương ứng 259 chunks — lên `FileSearchStore` của Google Gemini với 0 lỗi."

---

### Scene 3 (1:45 – 3:00) — Operations Console (Dashboard, Knowledge Base & Ingestion Monitor)
- **Screen:** Click through `Dashboard`, `Knowledge Base` (open a slide-over drawer), and `Ingestion Monitor` (open a job log drawer).
- **English:**
  > "Next, here is the SaaS Operations Console. On the Dashboard, we see real-time metrics: 59 total articles, 59 synced documents, the latest completed job, and honest live health checks for every service. In Knowledge Base, operators can search, filter by sync status, sort, paginate, and open any row in a slide-over drawer to inspect metadata and copy its SHA-256 hash. Ingestion Monitor tracks every CLI, cron, or manual run with Added, Updated, Skipped, and Failed counts."
- **Tiếng Việt:**
  > "Tiếp theo là giao diện vận hành. Trên Dashboard, bạn có thể thấy số liệu thật: 59 bài viết, 59 tài liệu đã `SYNCED`, trạng thái job gần nhất và bảng kiểm tra sức khỏe từng service. Ở trang Knowledge Base, người dùng có thể tìm kiếm, lọc theo trạng thái, sắp xếp, phân trang và mở drawer xem chi tiết cùng mã SHA-256 của từng bài. Trang Ingestion Monitor ghi lại lịch sử chạy với đầy đủ số lượng Added, Updated, Skipped và Failed."

---

### Scene 4 (3:00 – 4:15) — Grounded AI Chat, Citations & Fault-Tolerant Fallback
- **Screen:** Open `AI Chat`, click *"How do I add a YouTube video?"*, wait for the reply, and click one of the `Article URL:` links.
- **English:**
  > "Now let's test the core AI Chat workflow with the prompt: 'How do I add a YouTube video?'. The backend enforces the verbatim system instructions—helpful, concise, max 5 bullet points, grounded strictly in uploaded docs—and extracts up to 3 clickable `Article URL:` citations. For high availability, I designed a fault-tolerant provider chain: Gemini 2.0 Flash with `FileSearchStore` runs first, falling back automatically to Gemini 2.5 Flash, and then to Pollinations.ai grounded with a local Markdown retriever if free-tier quotas are exhausted."
- **Tiếng Việt:**
  > "Bây giờ mình test luồng AI Chat với câu hỏi 'How do I add a YouTube video?'. Backend giữ nguyên văn system prompt của đề bài — ngắn gọn, tối đa 5 gạch đầu dòng, chỉ trả lời dựa trên tài liệu đã nạp — và trích xuất tối đa 3 link `Article URL:` để người dùng bấm mở trực tiếp. Để hệ thống không bị gián đoạn khi hết quota miễn phí, mình thiết kế chuỗi Fault-Tolerant Fallback: ưu tiên Gemini 2.0 Flash + `FileSearchStore`, tự động chuyển sang Gemini 2.5 Flash, và tiếp tục fallback sang Pollinations.ai kết hợp tìm kiếm Markdown cục bộ nếu cần."

---

### Scene 5 (4:15 – 4:45) — Daily Automation, Docker & Wrap-up
- **Screen:** Show `Dockerfile`, `.github/workflows/daily-sync.yml`, and `Settings`.
- **English:**
  > "Finally, for daily automation, the root `Dockerfile` wraps `main.py` so `docker run` executes a single delta-sync pass and exits with code 0. The same job is scheduled daily at 06:00 UTC via GitHub Actions and Railway Cron, uploading run logs as artifacts. All 18 Python unit tests and both TypeScript builds pass cleanly. Thanks for watching!"
- **Tiếng Việt:**
  > "Cuối cùng, về tự động hóa hằng ngày, `Dockerfile` ở thư mục gốc đóng gói `main.py` để chạy 1 lần đồng bộ delta rồi thoát với mã `0`. Job này được lập lịch chạy lúc `06:00 UTC` mỗi ngày qua GitHub Actions và Railway Cron, đồng thời lưu log thành artifact. Toàn bộ 18 unit test Python và build TypeScript của Backend/Frontend đều pass. Cảm ơn mọi người đã theo dõi!"
