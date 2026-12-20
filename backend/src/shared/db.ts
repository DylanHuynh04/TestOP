import { Pool } from "pg";
import { config } from "./config";

export const pgPool = new Pool({
  connectionString: config.NODE_DATABASE_URL,
  max: 10,
  idleTimeoutMillis: 30_000,
  connectionTimeoutMillis: 5_000,
});

