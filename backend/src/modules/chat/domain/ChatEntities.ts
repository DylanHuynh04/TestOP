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

export interface AiAnswerResult {
  answer: string;
  citations: Citation[];
  model: string;
  usage: {
    inputTokens: number | null;
    outputTokens: number | null;
  };
  latencyMs: number;
}

