import crypto from "crypto";
import { pgPool } from "../../../shared/db";
import { logger } from "../../../shared/logger";
import { ChatMessage, Citation, Conversation } from "../domain/ChatEntities";

export class PostgresConversationRepository {
  private readonly memConversations = new Map<string, Conversation>();
  private readonly memMessages = new Map<string, ChatMessage[]>();

  async createConversation(title: string): Promise<Conversation> {
    try {
      const result = await pgPool.query(
        `INSERT INTO app.conversations (title) VALUES ($1)
         RETURNING id, title, created_at, updated_at`,
        [title]
      );
      const row = result.rows[0];
      return {
        id: row.id,
        title: row.title,
        createdAt: row.created_at.toISOString(),
        updatedAt: row.updated_at.toISOString(),
      };
    } catch (err) {
      logger.warn("PostgreSQL unavailable; using in-memory conversation fallback", {
        error: err instanceof Error ? err.message : String(err),
      });
      const now = new Date().toISOString();
      const conv: Conversation = {
        id: crypto.randomUUID(),
        title,
        createdAt: now,
        updatedAt: now,
      };
      this.memConversations.set(conv.id, conv);
      this.memMessages.set(conv.id, []);
      return conv;
    }
  }

  async listConversations(limit = 20): Promise<Conversation[]> {
    try {
      const result = await pgPool.query(
        `SELECT id, title, created_at, updated_at
         FROM app.conversations
         ORDER BY updated_at DESC
         LIMIT $1`,
        [limit]
      );
      return result.rows.map((row) => ({
        id: row.id,
        title: row.title,
        createdAt: row.created_at.toISOString(),
        updatedAt: row.updated_at.toISOString(),
      }));
    } catch {
      return Array.from(this.memConversations.values())
        .sort((a, b) => b.updatedAt.localeCompare(a.updatedAt))
        .slice(0, limit);
    }
  }

  async getConversation(id: string): Promise<Conversation | null> {
    try {
      const result = await pgPool.query(
        `SELECT id, title, created_at, updated_at FROM app.conversations WHERE id = $1`,
        [id]
      );
      if (result.rows.length === 0) return null;
      const row = result.rows[0];
      return {
        id: row.id,
        title: row.title,
        createdAt: row.created_at.toISOString(),
        updatedAt: row.updated_at.toISOString(),
      };
    } catch {
      return this.memConversations.get(id) ?? null;
    }
  }

  async listMessages(conversationId: string): Promise<ChatMessage[]> {
    try {
      const result = await pgPool.query(
        `SELECT id, conversation_id, role, content, citations, metadata, created_at
         FROM app.messages
         WHERE conversation_id = $1
         ORDER BY created_at ASC`,
        [conversationId]
      );
      return result.rows.map((row) => ({
        id: row.id,
        conversationId: row.conversation_id,
        role: row.role,
        content: row.content,
        citations: (row.citations ?? []) as Citation[],
        metadata: (row.metadata ?? {}) as Record<string, unknown>,
        createdAt: row.created_at.toISOString(),
      }));
    } catch {
      return this.memMessages.get(conversationId) ?? [];
    }
  }

  async addMessage(params: {
    conversationId: string;
    role: "USER" | "ASSISTANT";
    content: string;
    citations?: Citation[];
    metadata?: Record<string, unknown>;
  }): Promise<ChatMessage> {
    try {
      const result = await pgPool.query(
        `INSERT INTO app.messages (conversation_id, role, content, citations, metadata)
         VALUES ($1, $2, $3, $4::jsonb, $5::jsonb)
         RETURNING id, conversation_id, role, content, citations, metadata, created_at`,
        [
          params.conversationId,
          params.role,
          params.content,
          JSON.stringify(params.citations ?? []),
          JSON.stringify(params.metadata ?? {}),
        ]
      );
      await pgPool.query(`UPDATE app.conversations SET updated_at = NOW() WHERE id = $1`, [
        params.conversationId,
      ]);
      const row = result.rows[0];
      return {
        id: row.id,
        conversationId: row.conversation_id,
        role: row.role,
        content: row.content,
        citations: (row.citations ?? []) as Citation[],
        metadata: (row.metadata ?? {}) as Record<string, unknown>,
        createdAt: row.created_at.toISOString(),
      };
    } catch {
      const now = new Date().toISOString();
      const msg: ChatMessage = {
        id: crypto.randomUUID(),
        conversationId: params.conversationId,
        role: params.role,
        content: params.content,
        citations: params.citations ?? [],
        metadata: params.metadata ?? {},
        createdAt: now,
      };
      const existing = this.memMessages.get(params.conversationId) ?? [];
      existing.push(msg);
      this.memMessages.set(params.conversationId, existing);
      const conv = this.memConversations.get(params.conversationId);
      if (conv) conv.updatedAt = now;
      return msg;
    }
  }
}
