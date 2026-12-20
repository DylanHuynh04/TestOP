import axios from "axios";
import type {
  Article,
  ChatMessage,
  Conversation,
  DashboardSummary,
  HealthReport,
  IngestionJob,
  IngestionLog,
} from "../types/api";

const baseURL = import.meta.env.VITE_API_BASE_URL || "/api/v1";

export const apiClient = axios.create({
  baseURL,
  timeout: 35_000,
  headers: { "Content-Type": "application/json" },
});

export const api = {
  getHealth: async () => (await apiClient.get<HealthReport>("/health")).data,
  getSummary: async () =>
    (await apiClient.get<DashboardSummary>("/dashboard/summary")).data,

  listConversations: async () =>
    (await apiClient.get<{ items: Conversation[] }>("/chat/conversations")).data.items,
  createConversation: async (title?: string) =>
    (await apiClient.post<Conversation>("/chat/conversations", { title })).data,
  listMessages: async (conversationId: string) =>
    (
      await apiClient.get<{ items: ChatMessage[] }>(
        `/chat/conversations/${conversationId}/messages`
      )
    ).data.items,
  sendMessage: async (conversationId: string, question: string) =>
    (
      await apiClient.post<{ userMessage: ChatMessage; assistantMessage: ChatMessage }>(
        `/chat/conversations/${conversationId}/messages`,
        { question }
      )
    ).data,

  listArticles: async (params: { q?: string; status?: string; page?: number; pageSize?: number }) =>
    (
      await apiClient.get<{ items: Article[]; total: number; page: number; pageSize: number }>(
        "/knowledge/articles",
        { params }
      )
    ).data,

  listJobs: async (limit = 20) =>
    (await apiClient.get<{ items: IngestionJob[] }>("/ingestion/jobs", { params: { limit } })).data
      .items,
  getJobDetails: async (jobId: string) =>
    (
      await apiClient.get<{ job: IngestionJob; logs: IngestionLog[] }>(
        `/ingestion/jobs/${jobId}`
      )
    ).data,
  triggerIngestion: async () =>
    (await apiClient.post<{ status: string; message: string }>("/ingestion/jobs/run")).data,
};

