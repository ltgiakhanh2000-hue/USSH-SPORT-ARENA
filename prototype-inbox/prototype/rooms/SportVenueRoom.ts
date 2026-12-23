import { Room, Client } from "colyseus";
import { Schema, MapSchema, ArraySchema, StateView, type } from "@colyseus/schema";

export type MatchStatus = "AVAILABLE" | "WAITING" | "READY" | "PLAYING" | "RESULT" | "RESET";

export class CourtMatchState extends Schema {
  @type("string") status: MatchStatus = "AVAILABLE";
  @type("number") timerSec: number = 180;
  @type("number") scoreHome: number = 0;
  @type("number") scoreAway: number = 0;
  @type("number") ballX: number = -10;
  @type("number") ballZ: number = 4.2;
  @type(["string"]) queuePlayers = new ArraySchema<string>();
}

export class SportAvatar extends Schema {
  @type("string") sessionId: string = "";
  @type("string") role: "spectator" | "participant" = "spectator";
  @type("string") courtId: "none" | "courtA" | "courtB" = "none";
  @type("string") uniform: string = "polo1";
  @type("number") x: number = 0;
  @type("number") y: number = 1.85;
  @type("number") z: number = 6.5;
  @type("number") yaw: number = 0;
  @type("string") connState: "ACTIVE" | "RECONNECTING" | "NPC_REPLACED" = "ACTIVE";
}

export class SportVenueState extends Schema {
  @type({ map: SportAvatar }) avatars = new MapSchema<SportAvatar>();
  @type({ map: CourtMatchState }) courts = new MapSchema<CourtMatchState>();
}

export class SportVenueRoom extends Room<SportVenueState> {
  onCreate() {
    this.setState(new SportVenueState());
    this.state.courts.set("courtA", new CourtMatchState());
    this.state.courts.set("courtB", new CourtMatchState());

    this.setSimulationInterval((dtMs) => this.tickMatches(dtMs / 1000), 50);

    this.onMessage("join_queue", (client, courtId: "courtA" | "courtB") => {
      const court = this.state.courts.get(courtId);
      const av = this.state.avatars.get(client.sessionId);
      if (!court || !av || court.status === "PLAYING") return;
      if (!court.queuePlayers.includes(client.sessionId) && court.queuePlayers.length < 10) {
        court.queuePlayers.push(client.sessionId);
        if (court.status === "AVAILABLE") {
          court.status = "WAITING";
          court.timerSec = 120;
        }
        if (court.queuePlayers.length >= 2) {
          court.status = "READY";
          court.timerSec = 5;
        }
      }
    });

    this.onMessage("move", (client, msg: { x: number; y: number; z: number; yaw: number }) => {
      const av = this.state.avatars.get(client.sessionId);
      if (!av) return;
      av.x = msg.x; av.y = msg.y; av.z = msg.z; av.yaw = msg.yaw;
    });
  }

  private tickMatches(dt: number) {
    this.state.courts.forEach((court) => {
      if (court.status === "AVAILABLE") return;
      court.timerSec -= dt;
      if (court.timerSec <= 0) {
        if (court.status === "WAITING" || court.status === "READY") {
          court.status = "PLAYING";
          court.timerSec = 180;
        } else if (court.status === "PLAYING") {
          court.status = "RESULT";
          court.timerSec = 10;
        } else if (court.status === "RESULT") {
          court.status = "AVAILABLE";
          court.timerSec = 180;
          court.scoreHome = 0; court.scoreAway = 0;
          court.queuePlayers.clear();
        }
      }
    });
  }

  onJoin(client: Client, opts: { role?: "spectator" | "participant"; courtId?: "courtA" | "courtB"; uniform?: string }) {
    const av = new SportAvatar();
    av.sessionId = client.sessionId;
    av.role = opts.role ?? "spectator";
    av.courtId = av.role === "spectator" ? "none" : (opts.courtId ?? "courtA");
    av.uniform = opts.uniform ?? "polo1";
    this.state.avatars.set(client.sessionId, av);

    client.view = new StateView();
    this.state.avatars.forEach((other) => {
      if (av.role === "spectator" || other.role === "spectator" || other.courtId === av.courtId) {
        client.view!.add(other);
      }
    });
  }

  async onLeave(client: Client, consented: boolean) {
    const av = this.state.avatars.get(client.sessionId);
    if (!av) return;
    if (!consented && av.role === "participant") {
      av.connState = "RECONNECTING";
      try {
        await this.allowReconnection(client, 20);
        av.connState = "ACTIVE";
      } catch {
        av.connState = "NPC_REPLACED";
      }
    } else {
      this.state.avatars.delete(client.sessionId);
    }
  }
}