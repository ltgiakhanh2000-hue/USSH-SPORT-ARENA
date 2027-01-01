export type CharacterGender = "male" | "female";

export type BodyUniformId =
  | "polo_blue_collar"
  | "polo_white_collar"
  | "pe_navy";

export type HairStyleId =
  | "hair_p01_dinsai_quiff"
  | "hair_p02_pixar_hero_part"
  | "hair_p03_wavy_tousled"
  | "hair_m01_crop_textured"
  | "hair_m02_wavy_comma_perm"
  | "hair_m03_swept_pompadour"
  | "hair_m04_middle_part_comma"
  | "hair_f01_side_tucked_silky"
  | "hair_f02_fluffy_twintails"
  | "hair_f03_low_twin_buns"
  | "hair_f04_half_up_layered"
  | "hair_free_04_long_wavy_girl";

export interface CharacterAppearance {
  gender: CharacterGender;
  bodyId: BodyUniformId;
  hairId: HairStyleId;
  skinHex: string;
  hairHex: string;
}

export interface GenderOption {
  id: CharacterGender;
  label: string;
  glbPath: string;
}

export interface BodyOption {
  id: BodyUniformId;
  label: string;
  description: string;
  swatchHex: string;
  shirtTex: string;
  accentTex: string;
}

export interface HairOption {
  id: HairStyleId;
  code: string;
  label: string;
  gender: CharacterGender;
  glbPath: string;
  /** Optional local fine-tune in hair_socket space (metres / degrees). */
  offsetY?: number;
  offsetZ?: number;
  scaleMul?: number;
}

export interface ColorSwatch {
  label: string;
  hex: string;
}

export const GENDER_OPTIONS: readonly GenderOption[] = [
  {
    id: "male",
    label: "Nam",
    glbPath: "/assets/models/char_student_male_rigged.glb",
  },
  {
    id: "female",
    label: "Nữ",
    glbPath: "/assets/models/char_student_female_rigged.glb",
  },
] as const;

export const BODY_OPTIONS: readonly BodyOption[] = [
  {
    id: "polo_blue_collar",
    label: "Polo VNU-HCM (Cổ xanh)",
    description: "Áo trắng cổ xanh dương, sọc chéo navy & logo VNU-HCM thật",
    swatchHex: "#2B74C7",
    shirtTex: "/assets/textures/uniforms/tex_polo_blue_collar.png",
    accentTex: "/assets/textures/uniforms/tex_accent_blue.png",
  },
  {
    id: "polo_white_collar",
    label: "Polo VNU-HCM (Cổ trắng)",
    description: "Áo trắng thanh lịch phối sọc xéo hai bên hông",
    swatchHex: "#E5E9EE",
    shirtTex: "/assets/textures/uniforms/tex_polo_white_collar.png",
    accentTex: "/assets/textures/uniforms/tex_accent_white.png",
  },
  {
    id: "pe_navy",
    label: "Thể dục USSH (Xanh than)",
    description: "Đồng phục xanh than thể thao VNU-HCM",
    swatchHex: "#1F3354",
    shirtTex: "/assets/textures/uniforms/tex_pe_navy.png",
    accentTex: "/assets/textures/uniforms/tex_accent_navy.png",
  },
] as const;

export const HAIR_OPTIONS: readonly HairOption[] = [
  // 7 Male Modular Hairs
  {
    id: "hair_p02_pixar_hero_part",
    code: "P2",
    label: "Rẽ ngôi Pixar",
    gender: "male",
    glbPath: "/assets/models/hairs/hair_p02_pixar_hero_part.glb",
  },
  {
    id: "hair_p01_dinsai_quiff",
    code: "P1",
    label: "Quiff năng động",
    gender: "male",
    glbPath: "/assets/models/hairs/hair_p01_dinsai_quiff.glb",
  },
  {
    id: "hair_p03_wavy_tousled",
    code: "P3",
    label: "Xoăn sóng tự nhiên",
    gender: "male",
    glbPath: "/assets/models/hairs/hair_p03_wavy_tousled.glb",
  },
  {
    id: "hair_m01_crop_textured",
    code: "M1",
    label: "Crop xếp tầng",
    gender: "male",
    glbPath: "/assets/models/hairs/hair_m01_crop_textured.glb",
  },
  {
    id: "hair_m02_wavy_comma_perm",
    code: "M2",
    label: "Comma perm 7/3",
    gender: "male",
    glbPath: "/assets/models/hairs/hair_m02_wavy_comma_perm.glb",
  },
  {
    id: "hair_m03_swept_pompadour",
    code: "M3",
    label: "Pompadour vuốt ngược",
    gender: "male",
    glbPath: "/assets/models/hairs/hair_m03_swept_pompadour.glb",
  },
  {
    id: "hair_m04_middle_part_comma",
    code: "M4",
    label: "Ngôi 6/4 comma",
    gender: "male",
    glbPath: "/assets/models/hairs/hair_m04_middle_part_comma.glb",
  },
  // 5 Female Modular Hairs
  {
    id: "hair_f01_side_tucked_silky",
    code: "F1",
    label: "Vén tai cài kẹp",
    gender: "female",
    glbPath: "/assets/models/hairs/hair_f01_side_tucked_silky.glb",
  },
  {
    id: "hair_f02_fluffy_twintails",
    code: "F2",
    label: "Buộc hai bên",
    gender: "female",
    glbPath: "/assets/models/hairs/hair_f02_fluffy_twintails.glb",
  },
  {
    id: "hair_f03_low_twin_buns",
    code: "F3",
    label: "Búi thấp hai bên",
    gender: "female",
    glbPath: "/assets/models/hairs/hair_f03_low_twin_buns.glb",
  },
  {
    id: "hair_f04_half_up_layered",
    code: "F4",
    label: "Buộc nửa đầu",
    gender: "female",
    glbPath: "/assets/models/hairs/hair_f04_half_up_layered.glb",
  },
  {
    id: "hair_free_04_long_wavy_girl",
    code: "REF",
    label: "Dài uốn sóng mượt",
    gender: "female",
    glbPath: "/assets/models/hairs/hair_free_04_long_wavy_girl.glb",
  },
] as const;

export const DEFAULT_HAIR_BY_GENDER: Record<CharacterGender, HairStyleId> = {
  male: "hair_p02_pixar_hero_part",
  female: "hair_f01_side_tucked_silky",
};

export const SKIN_TONES: readonly ColorSwatch[] = [
  { label: "Sáng hồng", hex: "#fce0cd" },
  { label: "Sáng tự nhiên", hex: "#f5caa4" },
  { label: "Trung bình sáng", hex: "#e6b38a" },
  { label: "Ngăm nhẹ", hex: "#cf976b" },
  { label: "Nâu mật ong", hex: "#b07950" },
  { label: "Nâu ấm", hex: "#845537" },
] as const;

export const HAIR_COLORS: readonly ColorSwatch[] = [
  { label: "Đen tự nhiên", hex: "#26222c" },
  { label: "Nâu hạt dẻ", hex: "#4a2e20" },
  { label: "Nâu socola", hex: "#7a4a2a" },
  { label: "Vàng mật ong", hex: "#cfa050" },
  { label: "Đỏ rượu", hex: "#7c2329" },
  { label: "Xám khói", hex: "#7a828c" },
  { label: "Xanh đen", hex: "#24385c" },
  { label: "Hồng pastel", hex: "#d9829b" },
] as const;

export const DEFAULT_APPEARANCE: CharacterAppearance = {
  gender: "male",
  bodyId: "polo_blue_collar",
  hairId: DEFAULT_HAIR_BY_GENDER.male,
  skinHex: "#f5caa4",
  hairHex: "#26222c",
};

const STORAGE_KEY = "ussh_arena_character_appearance_v2";

export function loadSavedAppearance(): CharacterAppearance {
  if (typeof window === "undefined") return DEFAULT_APPEARANCE;
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return DEFAULT_APPEARANCE;
    const parsed = JSON.parse(raw) as Partial<CharacterAppearance>;
    const gender: CharacterGender =
      parsed.gender === "female" ? "female" : "male";
    const validBody = BODY_OPTIONS.some((b) => b.id === parsed.bodyId);
    const validHair = HAIR_OPTIONS.some((h) => h.id === parsed.hairId);
    return {
      gender,
      bodyId:
        validBody && parsed.bodyId ? parsed.bodyId : DEFAULT_APPEARANCE.bodyId,
      hairId:
        validHair && parsed.hairId
          ? parsed.hairId
          : DEFAULT_HAIR_BY_GENDER[gender],
      skinHex:
        typeof parsed.skinHex === "string"
          ? parsed.skinHex
          : DEFAULT_APPEARANCE.skinHex,
      hairHex:
        typeof parsed.hairHex === "string"
          ? parsed.hairHex
          : DEFAULT_APPEARANCE.hairHex,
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
  const gender: CharacterGender = Math.random() < 0.5 ? "male" : "female";
  const genderHairs = HAIR_OPTIONS.filter((h) => h.gender === gender);
  return {
    gender,
    bodyId: pick(BODY_OPTIONS).id,
    hairId: pick(genderHairs).id,
    skinHex: pick(SKIN_TONES).hex,
    hairHex: pick(HAIR_COLORS).hex,
  };
}
