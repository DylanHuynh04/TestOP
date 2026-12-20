import { NextFunction, Request, Response, Router } from "express";
import { CheckHealthUseCase } from "../../monitoring/application/CheckHealthUseCase";
import { aiServiceClient } from "../../../shared/httpClient";

export function createAnalyticsRouter(checkHealthUseCase: CheckHealthUseCase): Router {
  const router = Router();

  router.get("/summary", async (_req: Request, res: Response, next: NextFunction) => {
    try {
      const health = await checkHealthUseCase.execute();

      let totalArticles = 0;
      let indexedDocuments = 0;
      let lastJob: Record<string, unknown> | null = null;

      try {
        const [allArticles, syncedArticles, jobsResp] = await Promise.all([
          aiServiceClient.get<{ total: number }>("/internal/v1/articles", {
            params: { page: 1, pageSize: 1 },
            timeout: 5_000,
          }),
          aiServiceClient.get<{ total: number }>("/internal/v1/articles", {
            params: { status: "SYNCED", page: 1, pageSize: 1 },
            timeout: 5_000,
          }),
          aiServiceClient.get<{ items: Array<Record<string, unknown>> }>(
            "/internal/v1/ingestion/jobs",
            { params: { limit: 1 }, timeout: 5_000 }
          ),
        ]);
        totalArticles = allArticles.data.total ?? 0;
        indexedDocuments = syncedArticles.data.total ?? 0;
        lastJob = jobsResp.data.items?.[0] ?? null;
      } catch {
        // Keep dashboard resilient if AI service is starting up or offline
      }

      res.json({
        totalArticles,
        indexedDocuments,
        lastJob,
        counts: {
          added: Number(lastJob?.addedCount ?? 0),
          updated: Number(lastJob?.updatedCount ?? 0),
          skipped: Number(lastJob?.skippedCount ?? 0),
          failed: Number(lastJob?.failedCount ?? 0),
        },
        systemStatus: health.status,
      });
    } catch (err) {
      next(err);
    }
  });

  return router;
}

