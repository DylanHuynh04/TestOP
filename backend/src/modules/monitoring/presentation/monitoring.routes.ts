import { Router, Request, Response, NextFunction } from "express";
import { CheckHealthUseCase } from "../application/CheckHealthUseCase";

export function createMonitoringRouter(checkHealthUseCase: CheckHealthUseCase): Router {
  const router = Router();

  router.get("/health", async (_req: Request, res: Response, next: NextFunction) => {
    try {
      const report = await checkHealthUseCase.execute();
      res.status(200).json(report);
    } catch (err) {
      next(err);
    }
  });

  return router;
}

