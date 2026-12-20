import dotenv from "dotenv";
import path from "path";
import { z } from "zod";

dotenv.config({ path: path.resolve(process.cwd(), ".env") });
dotenv.config({ path: path.resolve(process.cwd(), "../.env") });

const EnvSchema = z.object({
  NODE_ENV: z.enum(["development", "production", "test"]).default("development"),
  BACKEND_PORT: z.coerce.number().int().positive().default(4000),
  NODE_DATABASE_URL: z
    .string()
    .min(1)
    .default("postgresql://beacon_user:change_me_in_production@localhost:5432/beacon_rag"),
  AI_SERVICE_BASE_URL: z.string().url().default("http://localhost:8000"),
  INTERNAL_SERVICE_TOKEN: z.string().default("change_me_shared_internal_token"),
  FRONTEND_ORIGIN: z.string().default("http://localhost:5173"),
  LOG_LEVEL: z.enum(["debug", "info", "warn", "error"]).default("info"),
});

export type AppConfig = z.infer<typeof EnvSchema>;

export const config: AppConfig = EnvSchema.parse(process.env);

