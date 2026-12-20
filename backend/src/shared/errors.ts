import { Request, Response, NextFunction } from "express";
import crypto from "crypto";
import { ZodError } from "zod";
import { logger } from "./logger";

export class AppError extends Error {
  constructor(
    public readonly statusCode: number,
    public readonly code: string,
    message: string
  ) {
    super(message);
    this.name = "AppError";
  }
}

export function requestIdMiddleware(req: Request, res: Response, next: NextFunction): void {
  const reqId = (req.headers["x-request-id"] as string) || `req_${crypto.randomBytes(6).toString("hex")}`;
  res.locals.requestId = reqId;
  res.setHeader("X-Request-Id", reqId);
  next();
}

export function errorHandler(err: unknown, _req: Request, res: Response, _next: NextFunction): void {
  const requestId = (res.locals.requestId as string) || `req_${crypto.randomBytes(6).toString("hex")}`;

  if (err instanceof AppError) {
    res.status(err.statusCode).json({
      error: { code: err.code, message: err.message, requestId },
    });
    return;
  }

  if (err instanceof ZodError) {
    res.status(400).json({
      error: {
        code: "VALIDATION_ERROR",
        message: err.issues.map((i) => `${i.path.join(".")}: ${i.message}`).join("; "),
        requestId,
      },
    });
    return;
  }

  logger.error("Unhandled gateway error", {
    requestId,
    error: err instanceof Error ? err.message : String(err),
  });

  res.status(500).json({
    error: {
      code: "INTERNAL_SERVER_ERROR",
      message: "An unexpected error occurred in the API gateway.",
      requestId,
    },
  });
}

