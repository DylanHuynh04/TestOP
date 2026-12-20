import axios from "axios";
import { AppError } from "../../../shared/errors";
import { aiServiceClient } from "../../../shared/httpClient";
import { AiAnswerResult } from "../domain/ChatEntities";

export class FastApiChatAdapter {
  async ask(question: string): Promise<AiAnswerResult> {
    try {
      const response = await aiServiceClient.post<AiAnswerResult>("/internal/v1/chat/ask", {
        question,
      });
      return response.data;
    } catch (err) {
      if (axios.isAxiosError(err)) {
        const upstreamMsg =
          (err.response?.data as { error?: { message?: string } })?.error?.message ??
          err.message;
        const status = err.response?.status && err.response.status < 500 ? err.response.status : 502;
        throw new AppError(status, "UPSTREAM_AI_ERROR", upstreamMsg);
      }
      throw new AppError(502, "UPSTREAM_AI_ERROR", "Failed to reach AI service.");
    }
  }
}

