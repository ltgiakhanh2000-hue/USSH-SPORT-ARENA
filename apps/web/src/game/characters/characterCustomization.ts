export type BodyUniformId = "Than_A" | "Than_B" | "Than_C";

export type HairStyleId =
  | "Toc_m1"
  | "Toc_m2"
  | "Toc_m3"
  | "Toc_m4"
  | "Toc_m5"
  | "Toc_m6"
  | "Toc_m7"
  | "Toc_f1"
  | "Toc_f2"
  | "Toc_f3"
  | "Toc_f4"
  | "Toc_f5"
  | "Toc_f6"
  | "Toc_f7";

export interface CharacterAppearance {
  bodyId: BodyUniformId;
  hairId: HairStyleId;
  skinHex: string;
  hairHex: string;
}

export interface BodyOption {
  id: BodyUniformId;
  label: string;
  description: string;
  swatchHex: string;
}

export interface HairOption {
  id: HairStyleId;
  label: string;
  gender: "male" | "female";
}

export interface ColorSwatch {
  label: string;
  hex: string;
}

export const BODY_OPTIONS: readonly BodyOption[] = [
  {
    id: "Than_A",
    label: "Polo VNU-HCM (Cổ xanh)",
    description: "Áo trắng cổ xanh dương, sọc chéo đặc trưng",
    swatchHex: "#168ed1",
  },
  {
    id: "Than_B",
    label: "Polo VNU-HCM (Cổ trắng)",
    description: "Áo trắng thanh lịch phối sọc xéo năng động",
    swatchHex: "#e5e9ee",
  },
  {
    id: "Than_C",
    label: "Thể dục USSH (Xanh than)",
    description: "Đồng phục xanh than thể thao VNU-HCM",
    swatchHex: "#1e2940",
  },
] as const;

export const HAIR_OPTIONS: readonly HairOption[] = [
  { id: "Toc_m1", label: "Tóc ngắn mái thưa", gender: "male" },
  { id: "Toc_m2", label: "Tóc vuốt layer", gender: "male" },
  { id: "Toc_m3", label: "Tóc gọn thể thao", gender: "male" },
  { id: "Toc_m4", label: "Tóc xoăn nhẹ", gender: "male" },
  { id: "Toc_m5", label: "Tóc rẽ ngôi", gender: "male" },
  { id: "Toc_m6", label: "Tóc mái xéo", gender: "male" },
  { id: "Toc_m7", label: "Tóc trẻ trung", gender: "male" },
  { id: "Toc_f1", label: "Tóc ngắn bob", gender: "female" },
  { id: "Toc_f2", label: "Tóc dài thẳng", gender: "female" },
  { id: "Toc_f3", label: "Tóc buộc đuôi ngựa", gender: "female" },
  { id: "Toc_f4", label: "Tóc ngang vai", gender: "female" },
  { id: "Toc_f5", label: "Tóc búi năng động", gender: "female" },
  { id: "Toc_f6", label: "Tóc buộc hai bên", gender: "female" },
  { id: "Toc_f7", label: "Tóc dài cài băng", gender: "female" },
] as const;

export const SKIN_TONES: readonly ColorSwatch[] = [
  { label: "Sáng hồng", hex: "#fce0cd" },
  { label: "Sáng tự nhiên", hex: "#f5caa4" },
  { label: "Trung bình sáng", hex: "#e6b38a" },
  { label: "Ngăm nhẹ", hex: "#cf976b" },
  { label: "Nâu mật ong", hex: "#b07950" },
  { label: "Nâu ấm", hex: "#845537" },
] as const;

export const HAIR_COLORS: readonly ColorSwatch[] = [
  { label: "Đen tự nhiên", hex: "#241e1c" },
  { label: "Nâu hạt dẻ", hex: "#4a2e20" },
  { label: "Nâu socola", hex: "#7a4a2a" },
  { label: "Vàng mật ong", hex: "#cfa050" },
  { label: "Đỏ rượu", hex: "#7c2329" },
  { label: "Xám khói", hex: "#7a828c" },
  { label: "Xanh đen", hex: "#24385c" },
  { label: "Hồng pastel", hex: "#d9829b" },
] as const;

export const DEFAULT_APPEARANCE: CharacterAppearance = {
  bodyId: "Than_A",
  hairId: "Toc_m1",
  skinHex: "#f5caa4",
  hairHex: "#241e1c",
};

const STORAGE_KEY = "ussh_arena_character_appearance_v1";

export function loadSavedAppearance(): CharacterAppearance {
  if (typeof window === "undefined") return DEFAULT_APPEARANCE;
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return DEFAULT_APPEARANCE;
    const parsed = JSON.parse(raw) as Partial<CharacterAppearance>;
    const validBody = BODY_OPTIONS.some((b) => b.id === parsed.bodyId);
    const validHair = HAIR_OPTIONS.some((h) => h.id === parsed.hairId);
    return {
      bodyId: validBody && parsed.bodyId ? parsed.bodyId : DEFAULT_APPEARANCE.bodyId,
      hairId: validHair && parsed.hairId ? parsed.hairId : DEFAULT_APPEARANCE.hairId,
      skinHex: typeof parsed.skinHex === "string" ? parsed.skinHex : DEFAULT_APPEARANCE.skinHex,
      hairHex: typeof parsed.hairHex === "string" ? parsed.hairHex : DEFAULT_APPEARANCE.hairHex,
    };
  } catch {
    return DEFAULT_APPEARANCE;
  }
}

export function saveAppearance(appearance: CharacterAppearance): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(appearance));
  } catch {
    // Ignore storage quota / privacy errors
  }
}

export function randomAppearance(): CharacterAppearance {
  const pick = <T,>(arr: readonly T[]): T =>
    arr[Math.floor(Math.random() * arr.length)];
  return {
    bodyId: pick(BODY_OPTIONS).id,
    hairId: pick(HAIR_OPTIONS).id,
    skinHex: pick(SKIN_TONES).hex,
    hairHex: pick(HAIR_COLORS).hex,
  };
}
