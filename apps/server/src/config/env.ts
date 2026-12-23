import { DEFAULT_PORTS } from "@ussh/shared";

export interface ServerEnv {
  port: number;
  host: string;
  clientOrigin: string;
  databaseUrl: string | undefined;
}

export function loadEnv(): ServerEnv {
  const rawPort = Number(process.env.PORT ?? DEFAULT_PORTS.SERVER);
  return {
    port: Number.isFinite(rawPort) && rawPort > 0 ? rawPort : DEFAULT_PORTS.SERVER,
    host: process.env.HOST?.trim() || "0.0.0.0",
    clientOrigin: process.env.CLIENT_ORIGIN?.trim() || "http://localhost:3000",
    databaseUrl: process.env.DATABASE_URL?.trim() || undefined,
  };
}
