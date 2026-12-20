import { NextFunction, Request, Response, Router } from "express";
import { aiServiceClient } from "../../../shared/httpClient";

export function createKnowledgeRouter(): Router {
  const router = Router();

  router.get("/articles", async (req: Request, res: Response, next: NextFunction) => {
    try {
      const response = await aiServiceClient.get("/internal/v1/articles", {
        params: {
          q: req.query.q || undefined,
          status: req.query.status || undefined,
          page: req.query.page || 1,
          pageSize: req.query.pageSize || 20,
        },
        timeout: 10_000,
      });
      res.json(response.data);
    } catch (err) {
      next(err);
    }
  });

  return router;
}

