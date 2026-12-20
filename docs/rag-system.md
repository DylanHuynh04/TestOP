# Retrieval-Augmented Generation (RAG)

## 1. Overview

The AI service (`ai-service/app/infrastructure/provider_factory.py`) orchestrates a **Fault-Tolerant RAG Chain** behind `LLMPort`:
1. **Primary:** Google Gemini `gemini-2.0-flash` + `FileSearchStore` (`google-genai` SDK).
2. **Fallback 1:** Google Gemini `gemini-2.5-flash` (same `FileSearchStore`, triggered on `429` / quota / transient error).
3. **Fallback 2:** Pollinations.ai OpenAI-compatible Text API grounded with `local_retriever.py` over `ai-service/data/articles/`.
4. **Fallback 3 (Optional):** OpenAI Responses API (`client.responses.create` with hosted `file_search`).

## 2. Fault-Tolerant Retrieval Flow

```mermaid
flowchart TD
    Q["User Question"] --> API["POST /api/v1/chat/conversations/:id/messages"]
    API --> UC["AnswerQuestionUseCase"]
    UC --> P1{"Gemini 2.0 Flash<br/>(FileSearchStore)"}
    P1 -->|"OK"| CIT["Extract up to 3 Article URLs"]
    P1 -->|"429 / Error"| P2{"Gemini 2.5 Flash<br/>(FileSearchStore)"}
    P2 -->|"OK"| CIT
    P2 -->|"429 / Error"| P3{"Pollinations.ai<br/>(+ local_retriever.py)"}
    P3 -->|"OK"| CIT
    P3 -->|"Error"| P4{"OpenAI Responses API<br/>(file_search)"}
    P4 -->|"OK"| CIT
    CIT --> RESP["Persist & Return Answer + Citations"]
```

## 3. Sequence Diagram

```mermaid
sequenceDiagram
    actor User
    participant App as React Frontend
    participant GW as Node.js Gateway
    participant AI as FastAPI AI Service
    participant Chain as FaultTolerantLLMAdapter
    participant Store as FileSearchStore / Vector Store / Local MD

    User->>App: Ask a support question
    App->>GW: Submit question
    GW->>AI: Forward request (/internal/v1/chat/ask)
    AI->>Chain: Send verbatim prompt & question
    Chain->>Store: Retrieve relevant document chunks
    Store-->>Chain: Excerpts + Article URLs
    Chain-->>AI: Generated response + grounding text
    AI->>AI: extract_citations (dedup, max 3 URLs)
    AI-->>GW: Answer, citations, model, usage, latencyMs
    GW-->>App: Return persisted message
    App-->>User: Render Markdown + clickable Article URLs
```

## 4. Response Constraints

Verbatim system instructions in `ai-service/app/infrastructure/openai/responses.py` (`OPTIBOT_SYSTEM_PROMPT`):
- Tone: helpful, factual, concise.
- Only answer using the uploaded docs.
- Max 5 bullet points; else link to the doc.
- Cite up to 3 `Article URL:` lines per reply.

## 5. Validation Scenario

**Test question:** *"How do I add a YouTube video?"*
- Verified end-to-end through `POST /api/v1/chat/conversations/:id/messages`: returned 4 concise bullet points grounded in the ingested YouTube guides + 3 unique `Article URL:` citations (`latencyMs: 1809`).
- Save the UI screenshot to `docs/screenshots/youtube-citation-check.png`.
