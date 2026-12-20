import { NextFunction, Request, Response, Router } from "express";
import { aiServiceClient } from "../../../shared/httpClient";

export function createIngestionRouter(): Router {
  const router = Router();

  router.get("/jobs", async (req: Request, res: Response, next: NextFunction) => {
    try {
      const response = await aiServiceClient.get("/internal/v1/ingestion/jobs", {
        params: { limit: req.query.limit || 20 },
        timeout: 10_000,
      });
      res.json(response.data);
    } catch (err) {
      next(err);
    }
  });

  router.get("/jobs/:id", async (req: Request, res: Response, next: NextFunction) => {
    try {
      const response = await aiServiceClient.get(
        `/internal/v1/ingestion/jobs/${req.params.id}`,
        { timeout: 10_000 }
      );
      res.json(response.data);
    } catch (err) {
      next(err);
    }
  });

  router.post("/jobs/run", async (_req: Request, res: Response, next: NextFunction) => {
    try {
      const response = await aiServiceClient.post("/internal/v1/ingestion/run", {}, { timeout: 10_000 });
      res.status(202).json(response.data);
    } catch (err) {
      next(err);
    }
  });

  return router;
}

