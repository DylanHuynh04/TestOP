import cors from "cors";
import express from "express";
import { config } from "./shared/config";
import { pgPool } from "./shared/db";
import { errorHandler, requestIdMiddleware } from "./shared/errors";
import { logger } from "./shared/logger";
import { createAnalyticsRouter } from "./modules/analytics/presentation/analytics.routes";
import { FastApiChatAdapter } from "./modules/chat/infrastructure/FastApiChatAdapter";
import { PostgresConversationRepository } from "./modules/chat/infrastructure/PostgresConversationRepository";
import { createChatRouter } from "./modules/chat/presentation/chat.routes";
import { createIngestionRouter } from "./modules/ingestion/presentation/ingestion.routes";
import { createKnowledgeRouter } from "./modules/knowledge/presentation/knowledge.routes";
import { CheckHealthUseCase } from "./modules/monitoring/application/CheckHealthUseCase";
import {
  FastApiHealthAdapter,
  PostgresHealthAdapter,
} from "./modules/monitoring/infrastructure/HealthAdapters";
import { createMonitoringRouter } from "./modules/monitoring/presentation/monitoring.routes";

function buildApp(): express.Application {
  const app = express();

  app.use(
    cors({
      origin: [config.FRONTEND_ORIGIN, "http://127.0.0.1:5173", "http://localhost:5173"],
      credentials: true,
    })
  );
  app.use(express.json({ limit: "2mb" }));
  app.use(requestIdMiddleware);

  // Composition root (DI wiring)
  const checkHealthUseCase = new CheckHealthUseCase(
    new PostgresHealthAdapter(),
    new FastApiHealthAdapter()
  );

  app.use("/api/v1", createMonitoringRouter(checkHealthUseCase));
  app.use("/api/v1/dashboard", createAnalyticsRouter(checkHealthUseCase));
  app.use(
    "/api/v1/chat",
    createChatRouter(new PostgresConversationRepository(), new FastApiChatAdapter())
  );
  app.use("/api/v1/knowledge", createKnowledgeRouter());
  app.use("/api/v1/ingestion", createIngestionRouter());
  app.use(errorHandler);

  return app;
}

const app = buildApp();
const server = app.listen(config.BACKEND_PORT, () => {
  logger.info("Node.js API Gateway listening", { port: config.BACKEND_PORT, env: config.NODE_ENV });
});

async function shutdown(signal: string): Promise<void> {
  logger.info("Shutting down gateway", { signal });
  server.close(async () => {
    await pgPool.end().catch(() => undefined);
    process.exit(0);
  });
}

process.on("SIGTERM", () => void shutdown("SIGTERM"));
process.on("SIGINT", () => void shutdown("SIGINT"));
