import { schema, t, type SchemaType } from "@colyseus/schema";

/**
 * Framework smoke-test state only.
 * Not used for production gameplay or sport rooms.
 */
export const SmokeState = schema({
  connectedClients: t.number().default(0),
  lastMessage: t.string().default("ready"),
});

export type SmokeState = SchemaType<typeof SmokeState>;
