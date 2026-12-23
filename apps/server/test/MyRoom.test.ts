import assert from "assert";
import { ColyseusTestServer, boot } from "@colyseus/testing";
import { SMOKE_ROOM_NAME } from "@ussh/shared";

import appConfig from "../src/app.config.js";
import { SmokeState } from "../src/state/SmokeState.js";

describe("USSH Colyseus smoke server", () => {
  let colyseus: ColyseusTestServer<typeof appConfig>;

  before(async () => {
    colyseus = await boot(appConfig);
  });

  after(async () => {
    await colyseus.shutdown();
  });

  beforeEach(async () => {
    await colyseus.cleanup();
  });

  it("connects to smoke_room and responds to ping", async () => {
    const room = await colyseus.createRoom<SmokeState>(SMOKE_ROOM_NAME, {});
    const client1 = await colyseus.connectTo(room);

    assert.strictEqual(client1.sessionId, room.clients[0].sessionId);

    const pong = await new Promise<{ sessionId: string }>((resolve) => {
      client1.onMessage("pong", (payload) => resolve(payload));
      client1.send("ping", { clientTime: Date.now() });
    });

    assert.strictEqual(pong.sessionId, client1.sessionId);
  });
});
