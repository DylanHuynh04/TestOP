# Retrieval-Augmented Generation (RAG)

## 1. Overview

OptiBot uses the OpenAI Responses API (`client.responses.create`) with the hosted `file_search` tool (`ai-service/app/infrastructure/openai/responses.py`) to retrieve relevant support documentation before generating an answer.

## 2. Retrieval and Generation

```mermaid
flowchart TD
    Q["User Question"] --> API["POST /api/v1/chat/conversations/:id/messages"]
    API --> PROMPT["Apply Verbatim OptiBot System Instructions"]
    PROMPT --> SEARCH["OpenAI file_search (max_num_results=8)"]
    SEARCH --> RETRIEVE["Retrieve Relevant Chunks"]
    RETRIEVE --> CONTEXT["Retrieved Document Context"]
    CONTEXT --> GENERATE["Generate Answer"]
    GENERATE --> CITATION["Extract up to 3 Article URL Citations"]
    CITATION --> RESPONSE["Persist & Return Answer"]
```

## 3. Sequence Diagram

```mermaid
sequenceDiagram
    actor User
    participant App as Frontend
    participant Gateway as Node.js Gateway
    participant AI as FastAPI AI Service
    participant API as OpenAI Responses API
    participant Store as Vector Store

    User->>App: Ask a support question
    App->>Gateway: Submit question
    Gateway->>AI: Forward request (/internal/v1/chat/ask)
    AI->>API: Send instructions and file_search
    API->>Store: Search indexed documents
    Store-->>API: Relevant document chunks
    API-->>AI: Generated response + file_search_call.results
    AI->>AI: Extract & deduplicate Article URL citations (max 3)
    AI-->>Gateway: Answer, citations, usage, latencyMs
    Gateway-->>App: Return response
    App-->>User: Display answer and clickable Article URLs
```

## 4. Response Constraints

Verbatim system instructions in `OPTIBOT_SYSTEM_PROMPT`:

- Identify as the customer-support bot for the configured Help Center.
- Tone: helpful, factual, concise.
- Only answer using the uploaded docs.
- Max 5 bullet points; else link to the doc.
- Cite up to 3 `Article URL:` lines per reply.

## 5. Validation Scenario

**Test question:** *"How do I add a YouTube video?"*

1. The answer is grounded in indexed support documentation.
2. The instructions are relevant to the question.
3. At least one valid original `Article URL:` is cited.
4. Store the live screenshot in `docs/screenshots/youtube-citation-check.png`.

