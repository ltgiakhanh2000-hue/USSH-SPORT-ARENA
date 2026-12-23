export type PlayerId = string;
export type RoomId = string;
export type CourtId = string;

export type SportId =
  | "futsal"
  | "volleyball"
  | "basketball"
  | "badminton"
  | "table_tennis"
  | "aerobics";

export type ParticipantRole = "participant" | "spectator" | "referee";

export type MatchLifecycleStatus =
  | "AVAILABLE"
  | "WAITING"
  | "READY"
  | "PLAYING"
  | "RESULT"
  | "RESET";

export interface DatabaseHealthStatus {
  configured: boolean;
  ok: boolean;
  latencyMs?: number;
  error?: string;
}

export interface ServerHealthResponse {
  status: "ok" | "degraded";
  service: string;
  timestamp: string;
  smokeRoom: string;
  database: DatabaseHealthStatus;
}

export interface SmokePingMessage {
  clientTime: number;
}

export interface SmokePongMessage {
  clientTime: number;
  serverTime: number;
  sessionId: string;
}
