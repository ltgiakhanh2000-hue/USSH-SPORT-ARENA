import "dotenv/config";
import { listen } from "@colyseus/tools";
import { loadEnv } from "./config/env.js";
import app from "./app.config.js";

const env = loadEnv();
console.log(
  `[server] Starting @ussh/server on ${env.host}:${env.port} (client origin: ${env.clientOrigin}, db configured: ${Boolean(env.databaseUrl)})`
);

listen(app, env.port);
