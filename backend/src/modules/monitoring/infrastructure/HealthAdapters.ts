import { pgPool } from "../../../shared/db";
import { aiServiceClient } from "../../../shared/httpClient";
import { AiServiceHealthPort, PostgresHealthPort } from "../application/CheckHealthUseCase";
import { ComponentHealth } from "../domain/HealthStatus";

export class PostgresHealthAdapter implements PostgresHealthPort {
  async check(): Promise<ComponentHealth> {
    try {
      await pgPool.query("SELECT 1");
      return { status: "ok" };
    } catch (err) {
      return {
        status: "error",
        detail: err instanceof Error ? err.message : "Database unreachable",
      };
    }
  }
}

interface FastApiHealthPayload {
  status: string;
  vectorStore?: {
    id?: string | null;
    status?: string;
    openaiKeyConfigured?: boolean;
  };
}

export class FastApiHealthAdapter implements AiServiceHealthPort {
  async check(): Promise<{ aiService: ComponentHealth; vectorStore: ComponentHealth }> {
    try {
      const response = await aiServiceClient.get<FastApiHealthPayload>("/internal/v1/health", {
        timeout: 5_000,
      });
      const data = response.data;
      const vsStatus = data.vectorStore?.status === "configured" ? "ok" : "unconfigured";

      return {
        aiService: { status: data.status === "ok" ? "ok" : "degraded" },
        vectorStore: {
          status: vsStatus,
          meta: {
            id: data.vectorStore?.id ?? null,
            openaiKeyConfigured: Boolean(data.vectorStore?.openaiKeyConfigured),
          },
        },
      };
    } catch (err) {
      const detail = err instanceof Error ? err.message : "AI service unreachable";
      return {
        aiService: { status: "error", detail },
        vectorStore: { status: "error", detail: "Unable to query via AI service" },
      };
    }
  }
}

