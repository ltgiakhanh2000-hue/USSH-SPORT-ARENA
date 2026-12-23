import { Client } from "@colyseus/sdk";
import {
  DEFAULT_PORTS,
  SMOKE_ROOM_NAME,
  type ServerHealthResponse,
  type SmokePongMessage,
} from "@ussh/shared";

export function getColyseusWsUrl(): string {
  return process.env.NEXT_PUBLIC_COLYSEUS_URL || `ws://localhost:${DEFAULT_PORTS.SERVER}`;
}

export function getColyseusHttpUrl(): string {
  return getColyseusWsUrl().replace(/^ws(s?):\/\//i, "http$1://");
}

export async function fetchServerHealth(): Promise<ServerHealthResponse> {
  const response = await fetch(`${getColyseusHttpUrl()}/health`, {
    method: "GET",
    cache: "no-store",
  });
  if (!response.ok) {
    throw new Error(`Health check returned HTTP ${response.status}`);
  }
  return (await response.json()) as ServerHealthResponse;
}

export interface SmokePingResult {
  sessionId: string;
  roundTripMs: number;
  serverTime: number;
}

export async function runColyseusSmokePing(): Promise<SmokePingResult> {
  const client = new Client(getColyseusWsUrl());
  const room = await client.joinOrCreate(SMOKE_ROOM_NAME);
  const startedAt = Date.now();

  try {
    const pong = await new Promise<SmokePongMessage>((resolve, reject) => {
      const timeout = window.setTimeout(() => {
        reject(new Error("Timed out waiting for smoke_room pong"));
      }, 5_000);

      room.onMessage("pong", (payload: SmokePongMessage) => {
        window.clearTimeout(timeout);
        resolve(payload);
      });

      room.send("ping", { clientTime: startedAt });
    });

    return {
      sessionId: pong.sessionId,
      roundTripMs: Date.now() - startedAt,
      serverTime: pong.serverTime,
    };
  } finally {
    await room.leave();
  }
}
