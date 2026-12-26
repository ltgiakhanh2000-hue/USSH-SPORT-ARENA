import type { Vector3 } from "@babylonjs/core";

export type ZoneId =
  | "plaza"
  | "entrance"
  | "court"
  | "grandstand"
  | "concourse"
  | "balcony"
  | "outdoor_courts"
  | "fitness";

export interface ZoneInfo {
  id: ZoneId;
  name: string;
  subtitle: string;
  accent: "sky" | "cyan" | "emerald" | "rose" | "amber";
}

export type UniformPresetId = "polo_v1" | "polo_v2" | "navy_pe";

export interface UniformPreset {
  id: UniformPresetId;
  label: string;
  description: string;
  swatchHex: string;
}

export const UNIFORM_PRESETS: readonly UniformPreset[] = [
  {
    id: "polo_v1",
    label: "Polo VNU-HCM (Cổ xanh)",
    description: "Áo trắng cổ xanh dương, sọc chéo navy & xanh da trời",
    swatchHex: "#0284c7",
  },
  {
    id: "polo_v2",
    label: "Polo VNU-HCM (Cổ trắng)",
    description: "Áo trắng tối giản, họa tiết sọc xéo hai bên hông",
    swatchHex: "#e2e8f0",
  },
  {
    id: "navy_pe",
    label: "Thể dục USSH (Xanh than)",
    description: "Áo thun xanh than VNU-HCM kèm quần thể thao sọc xanh",
    swatchHex: "#1e293b",
  },
] as const;

export type EmoteId =
  | "dance_callback"
  | "dance_apple"
  | "dance_shuffle"
  | "wave"
  | "clap";

export interface EmoteOption {
  id: EmoteId;
  label: string;
  icon: string;
}

export const EMOTE_OPTIONS: readonly EmoteOption[] = [
  { id: "dance_callback", label: "Nhảy Call Back", icon: "🕺" },
  { id: "dance_apple", label: "Nhảy Apple Pop", icon: "🍎" },
  { id: "dance_shuffle", label: "Nhảy Shuffle 2026", icon: "⚡" },
  { id: "wave", label: "Vẫy tay", icon: "👋" },
  { id: "clap", label: "Vỗ tay", icon: "👏" },
] as const;

export interface TourPoint {
  id: string;
  label: string;
  description: string;
  position: { x: number; y: number; z: number };
  yaw: number;
}

export const ARENA_LEVELS = {
  GROUND_Y: 0.0,
  APRON_Y: 0.75,
  CONCOURSE_Y: 6.2,
} as const;

export const TOUR_POINTS: readonly TourPoint[] = [
  {
    id: "plaza",
    label: "Sân trước & Mặt tiền",
    description: "Mái cong rộng, góc tường cong, thềm vòng cung & bồn cây",
    position: { x: 0, y: 0.02, z: 36.5 },
    yaw: Math.PI,
  },
  {
    id: "entrance",
    label: "Lối vào trung tâm (Mở)",
    description: "Thềm đá granite rộng, không màn chắn, WC hai bên mặt tiền",
    position: { x: 0, y: 0.77, z: 22.8 },
    yaw: Math.PI,
  },
  {
    id: "court",
    label: "Sân thi đấu đa năng",
    description: "Mặt sân bóng sáng, ghế chờ & máy làm mát mới",
    position: { x: -3.2, y: 0.77, z: -2.0 },
    yaw: 0.14,
  },
  {
    id: "grandstand",
    label: "Khán đài Đỏ – Xanh",
    description: "Đầy đủ dãy ghế xanh & đỏ — ngồi tùy ý bất kỳ ghế nào",
    position: { x: 0, y: 4.38, z: 13.89 },
    yaw: Math.PI,
  },
  {
    id: "concourse",
    label: "Hành lang USSH tầng trên",
    description: "Chữ USSH đỏ, nối vòng cung & cửa ra ban công tầng 2",
    position: { x: 16.5, y: 6.22, z: 17.6 },
    yaw: Math.PI / 2,
  },
  {
    id: "balcony_door",
    label: "Ban công Tầng 2 (Cửa mở)",
    description: "Đỉnh cầu thang cong bên trái, có cửa mở vào khán đài",
    position: { x: 22.8, y: 6.22, z: 9.8 },
    yaw: -Math.PI / 2,
  },
  {
    id: "outdoor_courts",
    label: "Sân cầu lông ngoài trời",
    description: "Bên trái nhà thi đấu kèm cầu thang cong ngoài trời",
    position: { x: 30.5, y: 0.77, z: 15.5 },
    yaw: -2.35,
  },
] as const;

export type InteractableKind =
  | "npc"
  | "sports_board"
  | "seat"
  | "fitness_pullup"
  | "fitness_bike"
  | "uniform_booth"
  | "door";

export interface InteractableItem {
  id: string;
  kind: InteractableKind;
  prompt: string;
  label: string;
  position: { x: number; y: number; z: number };
  radius: number;
  seatYaw?: number;
  dialogue?: readonly string[];
  npcRole?: string;
}

export const ZONE_DEFINITIONS: Record<ZoneId, ZoneInfo> = {
  plaza: {
    id: "plaza",
    name: "Quảng trường Sân trước",
    subtitle: "Sân vòng cung sức chứa ~200 người & bồn cây gạch",
    accent: "sky",
  },
  entrance: {
    id: "entrance",
    name: "Sảnh & Lối vào Trung tâm",
    subtitle: "Lối đi mở hoàn toàn – Tự do tham quan",
    accent: "cyan",
  },
  court: {
    id: "court",
    name: "Sân Thi Đấu Đa Năng",
    subtitle: "Futsal · Cầu lông · Bóng rổ · Bóng chuyền",
    accent: "sky",
  },
  grandstand: {
    id: "grandstand",
    name: "Khán đài Ghế Xanh – Đỏ",
    subtitle: "Nhấn [E] để ngồi vào bất kỳ ghế nào bạn muốn",
    accent: "rose",
  },
  concourse: {
    id: "concourse",
    name: "Hành lang Tầng trên (USSH)",
    subtitle: "Biểu tượng USSH & lối ra ban công tầng 2",
    accent: "rose",
  },
  balcony: {
    id: "balcony",
    name: "Ban công Tầng 2 (Ngoài trời)",
    subtitle: "Mở cửa [E] để đi thẳng vào khán đài",
    accent: "amber",
  },
  outdoor_courts: {
    id: "outdoor_courts",
    name: "Sân Cầu Lông Ngoài Trời",
    subtitle: "Khu vận động bên hông & cầu thang cong",
    accent: "emerald",
  },
  fitness: {
    id: "fitness",
    name: "Khu Dụng Cụ Tập Ngoài Trời",
    subtitle: "Xà đơn, xà kép & xe đạp tập",
    accent: "amber",
  },
};

export function getZoneAtPosition(pos: Vector3): ZoneInfo {
  const { x, y, z } = pos;

  if (y >= 5.3 && x >= 21.6 && x <= 26.2 && z >= 2.8 && z <= 12.2) {
    return ZONE_DEFINITIONS.balcony;
  }
  if (y >= 5.3 && z >= 9.0 && z <= 19.6 && Math.abs(x) <= 22.0) {
    return ZONE_DEFINITIONS.concourse;
  }
  if (y >= 5.3 && Math.abs(x) >= 18.8 && z >= -16.5 && z <= 18.0) {
    return ZONE_DEFINITIONS.concourse;
  }
  if (z >= 10.0 && z <= 19.6 && Math.abs(x) <= 4.3 && y < 4.5) {
    return ZONE_DEFINITIONS.entrance;
  }
  if (z >= 9.8 && z <= 18.2 && Math.abs(x) <= 21.0 && y >= 1.5) {
    return ZONE_DEFINITIONS.grandstand;
  }
  if (z >= -16.8 && z < 10.2 && Math.abs(x) <= 22.0) {
    return ZONE_DEFINITIONS.court;
  }
  if (x >= 22.2 && z >= -12.0 && z <= 22.5) {
    return ZONE_DEFINITIONS.outdoor_courts;
  }
  if (x <= -22.2 && z >= 10.0 && z <= 28.0) {
    return ZONE_DEFINITIONS.fitness;
  }
  return ZONE_DEFINITIONS.plaza;
}
