import {
  defineServer,
  defineRoom,
  monitor,
  playground,
  createRouter,
  createEndpoint,
} from "colyseus";
import { SMOKE_ROOM_NAME, type ServerHealthResponse } from "@ussh/shared";
import { loadEnv } from "./config/env.js";
import { checkDatabaseHealth, closeDatabasePool } from "./database/pool.js";
import { SmokeRoom } from "./rooms/SmokeRoom.js";

const env = loadEnv();

const server = defineServer({
  rooms: {
    [SMOKE_ROOM_NAME]: defineRoom(SmokeRoom),
  },

  routes: createRouter({
    health: createEndpoint("/health", { method: "GET" }, async (): Promise<ServerHealthResponse> => {
      const database = await checkDatabaseHealth();
      return {
        status: database.ok || !database.configured ? "ok" : "degraded",
        service: "@ussh/server",
        timestamp: new Date().toISOString(),
        smokeRoom: SMOKE_ROOM_NAME,
        database,
      };
    }),
  }),

  express: (app) => {
    app.use((req, res, next) => {
      const origin = req.headers.origin;
      if (origin && origin === env.clientOrigin) {
        res.setHeader("Access-Control-Allow-Origin", origin);
        res.setHeader("Access-Control-Allow-Methods", "GET,POST,OPTIONS");
        res.setHeader("Access-Control-Allow-Headers", "Content-Type,Authorization");
      }
      if (req.method === "OPTIONS") {
        res.status(204).end();
        return;
      }
      next();
    });

    app.get("/health", async (_req, res) => {
      const database = await checkDatabaseHealth();
      const body: ServerHealthResponse = {
        status: database.ok || !database.configured ? "ok" : "degraded",
        service: "@ussh/server",
        timestamp: new Date().toISOString(),
        smokeRoom: SMOKE_ROOM_NAME,
        database,
      };
      res.status(database.ok || !database.configured ? 200 : 503).json(body);
    });

    if (process.env.NODE_ENV !== "production") {
      app.use("/monitor", monitor());
      app.use("/", playground());
    }
  },
});

let shuttingDown = false;
async function gracefulShutdown(signal: string): Promise<void> {
  if (shuttingDown) return;
  shuttingDown = true;
  console.log(`[server] Received ${signal}, closing database pool...`);
  try {
    await closeDatabasePool();
  } catch (err) {
    console.error("[server] Error closing database pool:", err);
  }
}

process.once("SIGINT", () => {
  void gracefulShutdown("SIGINT");
});
process.once("SIGTERM", () => {
  void gracefulShutdown("SIGTERM");
});

export default server;
