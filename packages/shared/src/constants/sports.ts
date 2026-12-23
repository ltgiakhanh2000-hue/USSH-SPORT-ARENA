import type { SportId } from "../types/core.js";

export const SPORT_IDS = [
  "futsal",
  "volleyball",
  "basketball",
  "badminton",
  "table_tennis",
  "aerobics",
] as const satisfies readonly SportId[];

export interface SportSummary {
  id: SportId;
  label: string;
  capacityLabel: string;
  courtsLabel: string;
}

export const SPORTS_CATALOG: readonly SportSummary[] = [
  { id: "futsal", label: "Bóng đá trong nhà (Futsal)", capacityLabel: "5v5 · 10 người/sân", courtsLabel: "2 sân" },
  { id: "volleyball", label: "Bóng chuyền", capacityLabel: "5v5 · 10 người/sân", courtsLabel: "2 sân" },
  { id: "basketball", label: "Bóng rổ", capacityLabel: "5v5 · 10 người/sân", courtsLabel: "2 sân" },
  { id: "badminton", label: "Cầu lông", capacityLabel: "Đơn 2 / Đôi 4", courtsLabel: "4 sân" },
  { id: "table_tennis", label: "Bóng bàn", capacityLabel: "Đơn 2 / Đôi 4", courtsLabel: "4 bàn" },
  { id: "aerobics", label: "Aerobic Studio", capacityLabel: "Nhảy nhóm", courtsLabel: "1 studio · 4 vùng" },
] as const;

export const SMOKE_ROOM_NAME = "smoke_room";

export const DEFAULT_PORTS = {
  WEB: 3000,
  SERVER: 2567,
  POSTGRES: 5432,
} as const;

export const MATCH_TIMING_DEFAULTS = {
  WAIT_SEC: 120,
  PLAY_SEC: 180,
  READY_SEC: 5,
  RECONNECT_GRACE_SEC: 20,
} as const;
