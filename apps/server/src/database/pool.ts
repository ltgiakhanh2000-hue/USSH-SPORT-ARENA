import pg from "pg";
import type { DatabaseHealthStatus } from "@ussh/shared";
import { loadEnv } from "../config/env.js";

const { Pool } = pg;

let pool: pg.Pool | null = null;

function getPool(): pg.Pool | null {
  const { databaseUrl } = loadEnv();
  if (!databaseUrl) {
    return null;
  }

  if (!pool) {
    pool = new Pool({
      connectionString: databaseUrl,
      max: 5,
      idleTimeoutMillis: 30_000,
      connectionTimeoutMillis: 3_000,
    });

    pool.on("error", (err) => {
      console.error("[db] Unexpected idle client error:", err.message);
    });
  }

  return pool;
}

export async function checkDatabaseHealth(): Promise<DatabaseHealthStatus> {
  const activePool = getPool();
  if (!activePool) {
    return {
      configured: false,
      ok: false,
      error: "DATABASE_URL is not configured",
    };
  }

  const startedAt = Date.now();
  try {
    await activePool.query({ text: "SELECT 1", query_timeout: 3_000 } as pg.QueryConfig);
    return {
      configured: true,
      ok: true,
      latencyMs: Date.now() - startedAt,
    };
  } catch (err) {
    const message = err instanceof Error ? err.message : "Database check failed";
    return {
      configured: true,
      ok: false,
      latencyMs: Date.now() - startedAt,
      error: message,
    };
  }
}

export async function closeDatabasePool(): Promise<void> {
  if (pool) {
    const toClose = pool;
    pool = null;
    await toClose.end();
  }
}
