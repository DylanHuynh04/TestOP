export interface Citation {
  title: string;
  url: string;
}

export interface Conversation {
  id: string;
  title: string;
  createdAt: string;
  updatedAt: string;
}

export interface ChatMessage {
  id: string;
  conversationId: string;
  role: "USER" | "ASSISTANT";
  content: string;
  citations: Citation[];
  metadata: Record<string, unknown>;
  createdAt: string;
}

export interface Article {
  id: string;
  externalId: number;
  slug: string;
  title: string;
  sourceUrl: string;
  locale: string;
  currentSha256: string;
  syncStatus: "PENDING" | "SYNCED" | "FAILED";
  sourceUpdatedAt: string | null;
  updatedAt: string;
}

export interface IngestionJob {
  id: string;
  triggerType: string;
  status: string;
  addedCount: number;
  updatedCount: number;
  skippedCount: number;
  failedCount: number;
  totalChunksEmbedded: number;
  errorSummary: string | null;
  startedAt: string;
  finishedAt: string | null;
}

export interface IngestionLog {
  id: string;
  articleId: string | null;
  action: string;
  message: string;
  metadata: Record<string, unknown>;
  createdAt: string;
}

export interface DashboardSummary {
  totalArticles: number;
  indexedDocuments: number;
  lastJob: IngestionJob | null;
  counts: {
    added: number;
    updated: number;
    skipped: number;
    failed: number;
  };
  systemStatus: "ok" | "degraded";
}

export interface HealthReport {
  status: "ok" | "degraded";
  timestamp: string;
  services: Record<
    string,
    { status: string; detail?: string; meta?: Record<string, unknown> }
  >;
}

