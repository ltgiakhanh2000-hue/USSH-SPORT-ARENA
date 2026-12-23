import { Room, type Client, type CloseCode } from "colyseus";
import type { SmokePingMessage, SmokePongMessage } from "@ussh/shared";
import { SmokeState } from "../state/SmokeState.js";

/**
 * Minimal framework smoke-test room used solely to verify
 * Colyseus 0.18 WebSocket transport and SDK connectivity.
 * Do NOT implement gameplay logic here.
 */
export class SmokeRoom extends Room<{ state: SmokeState }> {
  maxClients = 16;
  state = new SmokeState();

  messages = {
    ping: (client: Client, payload?: Partial<SmokePingMessage>) => {
      const clientTime = typeof payload?.clientTime === "number" ? payload.clientTime : Date.now();
      const response: SmokePongMessage = {
        clientTime,
        serverTime: Date.now(),
        sessionId: client.sessionId,
      };
      this.state.lastMessage = `ping:${client.sessionId.slice(0, 6)}`;
      client.send("pong", response);
    },
  };

  onCreate() {
    this.state.connectedClients = 0;
    this.state.lastMessage = "created";
  }

  onJoin(client: Client) {
    this.state.connectedClients = this.clients.length;
    console.log(`[SmokeRoom] ${client.sessionId} joined (${this.clients.length} connected)`);
  }

  onLeave(client: Client, code: CloseCode) {
    this.state.connectedClients = Math.max(0, this.clients.length - 1);
    console.log(`[SmokeRoom] ${client.sessionId} left (code ${code})`);
  }

  onDispose() {
    console.log(`[SmokeRoom] room ${this.roomId} disposed`);
  }
}
