import { NextFunction, Request, Response, Router } from "express";
import { z } from "zod";
import { AppError } from "../../../shared/errors";
import { FastApiChatAdapter } from "../infrastructure/FastApiChatAdapter";
import { PostgresConversationRepository } from "../infrastructure/PostgresConversationRepository";

const CreateConversationSchema = z.object({
  title: z.string().trim().min(1).max(120).optional(),
});

const AskMessageSchema = z.object({
  question: z.string().trim().min(1).max(2000),
});

export function createChatRouter(
  repo: PostgresConversationRepository,
  aiAdapter: FastApiChatAdapter
): Router {
  const router = Router();

  router.post("/conversations", async (req: Request, res: Response, next: NextFunction) => {
    try {
      const body = CreateConversationSchema.parse(req.body ?? {});
      const conversation = await repo.createConversation(body.title ?? "New OptiBot Chat");
      res.status(201).json(conversation);
    } catch (err) {
      next(err);
    }
  });

  router.get("/conversations", async (req: Request, res: Response, next: NextFunction) => {
    try {
      const limit = Math.min(Math.max(Number(req.query.limit) || 20, 1), 100);
      const items = await repo.listConversations(limit);
      res.json({ items });
    } catch (err) {
      next(err);
    }
  });

  router.get(
    "/conversations/:id/messages",
    async (req: Request, res: Response, next: NextFunction) => {
      try {
        const items = await repo.listMessages(String(req.params.id));
        res.json({ items });
      } catch (err) {
        next(err);
      }
    }
  );

  router.post(
    "/conversations/:id/messages",
    async (req: Request, res: Response, next: NextFunction) => {
      try {
        const body = AskMessageSchema.parse(req.body);
        const conv = await repo.getConversation(String(req.params.id));
        if (!conv) {
          throw new AppError(404, "CONVERSATION_NOT_FOUND", "Conversation not found.");
        }

        const userMessage = await repo.addMessage({
          conversationId: conv.id,
          role: "USER",
          content: body.question,
        });

        const aiResult = await aiAdapter.ask(body.question);
        const assistantMessage = await repo.addMessage({
          conversationId: conv.id,
          role: "ASSISTANT",
          content: aiResult.answer,
          citations: aiResult.citations,
          metadata: {
            model: aiResult.model,
            latencyMs: aiResult.latencyMs,
            usage: aiResult.usage,
          },
        });

        res.status(201).json({ userMessage, assistantMessage });
      } catch (err) {
        next(err);
      }
    }
  );

  return router;
}
