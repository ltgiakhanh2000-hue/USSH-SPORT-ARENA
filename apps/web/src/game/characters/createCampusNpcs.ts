import { Scene } from "@babylonjs/core";
import type { InteractableItem } from "../scenes/arenaLayout";
import type { CharacterAppearance } from "./characterCustomization";
import {
  createRiggedAvatar,
  type AvatarAnimState,
  type RiggedAvatarHandle,
} from "./createRiggedAvatar";

export interface CampusNpc {
  id: string;
  avatar: RiggedAvatarHandle;
  anim: AvatarAnimState;
}

export interface CreateCampusNpcsResult {
  npcs: CampusNpc[];
  interactables: InteractableItem[];
  update: (dt: number) => void;
  dispose: () => void;
}

export function createCampusNpcs(scene: Scene): CreateCampusNpcsResult {
  const specs: Array<{
    id: string;
    name: string;
    role: string;
    position: { x: number; y: number; z: number };
    yaw: number;
    appearance: CharacterAppearance;
    anim: AvatarAnimState;
    dialogue: readonly string[];
  }> = [
    {
      id: "npc_guide_plaza",
      name: "Minh Anh (Hướng dẫn viên)",
      role: "CLB Sinh viên USSH",
      position: { x: 4.8, y: 0.0, z: 30.2 },
      yaw: 0.35,
      appearance: {
        gender: "female",
        bodyId: "polo_blue_collar",
        hairId: "hair_f01_side_tucked_silky",
        skinHex: "#fce0cd",
        hairHex: "#26222c",
      },
      anim: "wave",
      dialogue: [
        "Chào mừng bạn đến với Nhà thi đấu đa năng USSH!",
        "Bấm nút [Nhân vật (U)] ở góc trên phải để chọn Nam/Nữ, 3 mẫu đồng phục VNU-HCM, 12 kiểu tóc rời, màu tóc và màu da trên mô hình có khung xương 3D mới.",
        "Lối vào trung tâm đã mở hoàn toàn dưới mái che xanh biển trong suốt — cứ đi thẳng vào tham quan nhé!",
      ],
    },
    {
      id: "npc_coordinator_hall",
      name: "Thầy Hoàng (Điều phối viên)",
      role: "Ban quản lý sân",
      position: { x: 2.9, y: 0.75, z: 16.2 },
      yaw: -0.9,
      appearance: {
        gender: "male",
        bodyId: "pe_navy",
        hairId: "hair_m04_middle_part_comma",
        skinHex: "#e6b38a",
        hairHex: "#26222c",
      },
      anim: "idle",
      dialogue: [
        "Đây là hành lang mở dẫn thẳng vào sân thi đấu đa năng; WC Nam và WC Nữ đã chuyển ra hai bên tường mặt tiền.",
        "Hai bên hành lang có cầu thang chữ U dẫn lên khán đài ghế xanh – đỏ và hành lang chữ USSH tầng trên.",
      ],
    },
    {
      id: "npc_player_court",
      name: "Gia Bảo (Cầu lông)",
      role: "Đội tuyển USSH",
      position: { x: -8.5, y: 0.75, z: 1.5 },
      yaw: 1.4,
      appearance: {
        gender: "male",
        bodyId: "pe_navy",
        hairId: "hair_m01_crop_textured",
        skinHex: "#cf976b",
        hairHex: "#26222c",
      },
      anim: "clap",
      dialogue: [
        "Giàn thép đã được bố trí đối xứng 6 khung, không còn che khuất bảng 'Tự tôi ngày nào cũng tập - Hồ Chí Minh' nữa!",
        "Bạn có thể tự do khám phá toàn bộ mặt sân bóng xanh dương – xanh lá bóng sáng này.",
      ],
    },
    {
      id: "npc_spectator_red",
      name: "Khánh Vy (Khán giả)",
      role: "Sinh viên K25",
      // Exact seat pan position of Red VIP Row 5 (ry = 4.38 + 0.14 = 4.52, z = 13.89, x = 1.34)
      position: { x: 1.34, y: 4.52, z: 13.89 },
      yaw: Math.PI,
      appearance: {
        gender: "female",
        bodyId: "polo_white_collar",
        hairId: "hair_free_04_long_wavy_girl",
        skinHex: "#f5caa4",
        hairHex: "#4a2e20",
      },
      anim: "sit",
      dialogue: [
        "Ngồi trên ghế đỏ VIP nhìn xuống toàn cảnh sân đấu cực kỳ thoáng và chân thực luôn!",
        "Hai bên khu ghế đỏ đã có lan can xám chắn an toàn để không ai trượt xuống.",
      ],
    },
    {
      id: "npc_spectator_blue",
      name: "Tuấn Kiệt (Cổ động viên)",
      role: "Khoa Báo chí",
      // Exact seat pan position of Blue Wing Row 3 (ry = 3.34 + 0.14 = 3.48, z = 12.17, x = -10.24)
      position: { x: -10.24, y: 3.48, z: 12.17 },
      yaw: Math.PI,
      appearance: {
        gender: "male",
        bodyId: "polo_blue_collar",
        hairId: "hair_m02_wavy_comma_perm",
        skinHex: "#e6b38a",
        hairHex: "#24385c",
      },
      anim: "sit",
      dialogue: [
        "Cầu thang lên khán đài đã bỏ lan can phía ghế để mình đi thẳng vào từng dãy ghế xanh dương rất tiện!",
        "Bạn có thể lại gần bất kỳ ghế xanh hoặc đỏ nào nhấn [E] để ngồi cùng mình.",
      ],
    },
    {
      id: "npc_outdoor_badminton",
      name: "Thảo Nguyên (Sân ngoài trời)",
      role: "CLB Thể thao",
      // TRUE LEFT side (+X when facing the arena front!)
      position: { x: 27.6, y: 0.75, z: 6.2 },
      yaw: -2.2,
      appearance: {
        gender: "female",
        bodyId: "polo_white_collar",
        hairId: "hair_f04_half_up_layered",
        skinHex: "#f5caa4",
        hairHex: "#26222c",
      },
      anim: "dance_apple",
      dialogue: [
        "Sân cầu lông ngoài trời và cầu thang cong đã được đặt đúng bên trái nhà thi đấu theo ảnh thực tế rồi!",
        "Leo cầu thang cong lên ban công tầng 2 rồi nhấn [E] mở cửa để đi thẳng vào khán đài nhé.",
      ],
    },
  ];

  const npcs: CampusNpc[] = [];
  const interactables: InteractableItem[] = [];

  for (const s of specs) {
    const avatar = createRiggedAvatar(scene, {
      name: s.id,
      appearance: s.appearance,
      nametag: s.name.split(" (")[0],
    });
    avatar.root.position.set(s.position.x, s.position.y, s.position.z);
    avatar.root.rotation.y = s.yaw;
    npcs.push({ id: s.id, avatar, anim: s.anim });

    interactables.push({
      id: s.id,
      kind: "npc",
      label: s.name,
      npcRole: s.role,
      prompt: `Trò chuyện với ${s.name.split(" (")[0]}`,
      position: s.position,
      radius: 3.1,
      dialogue: s.dialogue,
    });
  }

  return {
    npcs,
    interactables,
    update: (dt: number) => {
      for (const n of npcs) {
        n.avatar.update(dt, n.anim);
      }
    },
    dispose: () => {
      for (const n of npcs) {
        n.avatar.dispose();
      }
    },
  };
}
