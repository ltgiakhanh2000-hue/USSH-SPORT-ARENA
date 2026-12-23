import { Room, Client } from "colyseus";
import { Schema, MapSchema, type } from "@colyseus/schema";

export class PlazaPlayer extends Schema {
  @type("string") sessionId: string = "";
  @type("string") uniform: string = "polo1";
  @type("number") x: number = 0;
  @type("number") y: number = 1.1;
  @type("number") z: number = -28;
  @type("number") yaw: number = 0;
}

export class VenueState extends Schema {
  @type({ map: PlazaPlayer }) players = new MapSchema<PlazaPlayer>();
}

export class VenueRoom extends Room<VenueState> {
  maxClients = 100;

  onCreate() {
    this.setState(new VenueState());
    this.onMessage("move", (client, msg: { x: number; y: number; z: number; yaw: number }) => {
      const p = this.state.players.get(client.sessionId);
      if (!p) return;
      p.x = msg.x; p.y = msg.y; p.z = msg.z; p.yaw = msg.yaw;
    });
  }

  onJoin(client: Client, options: { uniform?: string }) {
    const p = new PlazaPlayer();
    p.sessionId = client.sessionId;
    p.uniform = options.uniform ?? "polo1";
    this.state.players.set(client.sessionId, p);
  }

  onLeave(client: Client) {
    this.state.players.delete(client.sessionId);
  }
}