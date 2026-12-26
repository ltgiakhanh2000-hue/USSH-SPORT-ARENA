import { DynamicTexture, Scene, Texture } from "@babylonjs/core";
import type { UniformPresetId } from "./arenaLayout";

/**
 * High-craft procedural textures faithful to the 21 USSH reference photos:
 * - Multi-sport glossy sky-blue & emerald-green indoor court floor
 * - Outdoor sky-blue badminton courts
 * - Unified granite stone terrace & curved steps texture
 * - Brushed concrete tier/step contrast texture
 * - Interlocking brick walkway & planter masonry textures
 * - Lush multi-tone campus grass texture
 * - Clean entrance sign ("NHÀ THI ĐẤU ĐA NĂNG")
 * - Back-wall banner ("TỰ TÔI NGÀY NÀO CŨNG TẬP - HỒ CHÍ MINH") with
 *   5-ring athletics emblem (left) & rectangular Vietnamese flag (right)
 * - 3 authentic VNU-HCM / USSH student uniform presets
 */

function seededRand(seed: number): () => number {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

export function createGraniteTerraceTexture(
  scene: Scene,
  uScale = 4,
  vScale = 4,
  name = "graniteTerraceTex"
): DynamicTexture {
  const tex = new DynamicTexture(name, { width: 512, height: 512 }, scene, true);
  const ctx = tex.getContext() as CanvasRenderingContext2D;
  const rand = seededRand(42);

  // Clean light architectural granite base
  ctx.fillStyle = "#c9d0d8";
  ctx.fillRect(0, 0, 512, 512);

  // Tile blocks with subtle shade variation
  const tiles = 4;
  const sz = 512 / tiles;
  for (let gx = 0; gx < tiles; gx++) {
    for (let gy = 0; gy < tiles; gy++) {
      const shade = Math.floor(194 + rand() * 20);
      ctx.fillStyle = `rgb(${shade - 4}, ${shade}, ${shade + 7})`;
      ctx.fillRect(gx * sz + 2, gy * sz + 2, sz - 4, sz - 4);
    }
  }

  // Fine mineral grain speckles
  for (let i = 0; i < 3200; i++) {
    const x = rand() * 512;
    const y = rand() * 512;
    const dark = rand() > 0.5;
    ctx.fillStyle = dark ? "rgba(70,82,96,0.12)" : "rgba(255,255,255,0.18)";
    ctx.fillRect(x, y, 2, 2);
  }

  // Crisp subtle grout seams
  ctx.strokeStyle = "rgba(85, 98, 114, 0.36)";
  ctx.lineWidth = 3;
  for (let i = 0; i <= tiles; i++) {
    ctx.beginPath();
    ctx.moveTo(i * sz, 0);
    ctx.lineTo(i * sz, 512);
    ctx.moveTo(0, i * sz);
    ctx.lineTo(512, i * sz);
    ctx.stroke();
  }

  tex.wrapU = Texture.WRAP_ADDRESSMODE;
  tex.wrapV = Texture.WRAP_ADDRESSMODE;
  tex.uScale = uScale;
  tex.vScale = vScale;
  tex.update();
  return tex;
}

export function createBrickWalkwayTexture(
  scene: Scene,
  uScale = 3,
  vScale = 6,
  name = "brickWalkwayTex"
): DynamicTexture {
  const tex = new DynamicTexture(name, { width: 512, height: 512 }, scene, true);
  const ctx = tex.getContext() as CanvasRenderingContext2D;
  const rand = seededRand(101);

  ctx.fillStyle = "#8a7a70";
  ctx.fillRect(0, 0, 512, 512);

  const rows = 8;
  const cols = 4;
  const bh = 512 / rows;
  const bw = 512 / cols;

  for (let r = 0; r < rows; r++) {
    const offset = r % 2 === 0 ? 0 : bw * 0.5;
    for (let c = -1; c <= cols; c++) {
      const x = c * bw + offset;
      const y = r * bh;
      // Blend warm terracotta & muted gray pavers like Vietnamese university paths
      const isGray = rand() < 0.22;
      if (isGray) {
        const g = 148 + Math.floor(rand() * 26);
        ctx.fillStyle = `rgb(${g}, ${g - 2}, ${g - 5})`;
      } else {
        const rr = 166 + Math.floor(rand() * 30);
        const gg = 96 + Math.floor(rand() * 22);
        const bb = 82 + Math.floor(rand() * 18);
        ctx.fillStyle = `rgb(${rr}, ${gg}, ${bb})`;
      }
      ctx.fillRect(x + 3, y + 3, bw - 6, bh - 6);
      // Slight bevel highlight
      ctx.fillStyle = "rgba(255,255,255,0.12)";
      ctx.fillRect(x + 3, y + 3, bw - 6, 4);
    }
  }

  tex.wrapU = Texture.WRAP_ADDRESSMODE;
  tex.wrapV = Texture.WRAP_ADDRESSMODE;
  tex.uScale = uScale;
  tex.vScale = vScale;
  tex.update();
  return tex;
}

export function createBrickPlanterTexture(
  scene: Scene,
  uScale = 4,
  vScale = 1
): DynamicTexture {
  const tex = new DynamicTexture("brickPlanterTex", { width: 512, height: 128 }, scene, true);
  const ctx = tex.getContext() as CanvasRenderingContext2D;
  const rand = seededRand(202);

  ctx.fillStyle = "#c8beb6"; // Mortar
  ctx.fillRect(0, 0, 512, 128);

  const rows = 4;
  const cols = 8;
  const bh = 128 / rows;
  const bw = 512 / cols;

  for (let r = 0; r < rows; r++) {
    const off = r % 2 === 0 ? 0 : bw * 0.5;
    for (let c = -1; c <= cols; c++) {
      const rr = 168 + Math.floor(rand() * 34);
      const gg = 76 + Math.floor(rand() * 22);
      const bb = 56 + Math.floor(rand() * 18);
      ctx.fillStyle = `rgb(${rr}, ${gg}, ${bb})`;
      ctx.fillRect(c * bw + off + 2, r * bh + 2, bw - 4, bh - 4);
    }
  }

  tex.wrapU = Texture.WRAP_ADDRESSMODE;
  tex.wrapV = Texture.WRAP_ADDRESSMODE;
  tex.uScale = uScale;
  tex.vScale = vScale;
  tex.update();
  return tex;
}

export function createCampusGrassTexture(
  scene: Scene,
  uScale = 12,
  vScale = 12
): DynamicTexture {
  const tex = new DynamicTexture("campusGrassTex", { width: 512, height: 512 }, scene, true);
  const ctx = tex.getContext() as CanvasRenderingContext2D;
  const rand = seededRand(303);

  ctx.fillStyle = "#4d9143";
  ctx.fillRect(0, 0, 512, 512);

  // Soft dappled meadow patches
  for (let i = 0; i < 65; i++) {
    const x = rand() * 512;
    const y = rand() * 512;
    const rad = 24 + rand() * 68;
    const light = rand() > 0.45;
    ctx.fillStyle = light ? "rgba(116,178,76,0.22)" : "rgba(44,98,38,0.22)";
    ctx.beginPath();
    ctx.arc(x, y, rad, 0, Math.PI * 2);
    ctx.fill();
  }

  // Fine blade flecks
  for (let i = 0; i < 4200; i++) {
    const x = rand() * 512;
    const y = rand() * 512;
    ctx.fillStyle = rand() > 0.5 ? "rgba(138,200,90,0.24)" : "rgba(34,76,28,0.22)";
    ctx.fillRect(x, y, 2, 5);
  }

  tex.wrapU = Texture.WRAP_ADDRESSMODE;
  tex.wrapV = Texture.WRAP_ADDRESSMODE;
  tex.uScale = uScale;
  tex.vScale = vScale;
  tex.update();
  return tex;
}

export function createConcreteStepTexture(
  scene: Scene,
  uScale = 6,
  vScale = 1
): DynamicTexture {
  const tex = new DynamicTexture("concreteTierTex", { width: 512, height: 256 }, scene, true);
  const ctx = tex.getContext() as CanvasRenderingContext2D;
  const rand = seededRand(404);

  ctx.fillStyle = "#bcc5ce";
  ctx.fillRect(0, 0, 512, 256);

  // Fine architectural aggregate speckle
  for (let i = 0; i < 2000; i++) {
    ctx.fillStyle = rand() > 0.5 ? "rgba(70,80,92,0.10)" : "rgba(255,255,255,0.10)";
    ctx.fillRect(rand() * 512, rand() * 256, 3, 2);
  }

  // Expansion joint lines
  ctx.strokeStyle = "rgba(72,82,94,0.28)";
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(256, 0);
  ctx.lineTo(256, 256);
  ctx.stroke();

  // Subtle dark step edge shading
  ctx.fillStyle = "rgba(50,62,74,0.25)";
  ctx.fillRect(0, 0, 512, 14);
  ctx.fillRect(0, 242, 512, 14);

  tex.wrapU = Texture.WRAP_ADDRESSMODE;
  tex.wrapV = Texture.WRAP_ADDRESSMODE;
  tex.uScale = uScale;
  tex.vScale = vScale;
  tex.update();
  return tex;
}

export function createIndoorCourtTexture(scene: Scene): DynamicTexture {
  const tex = new DynamicTexture("indoorCourtTex", { width: 2048, height: 1024 }, scene, true);
  const ctx = tex.getContext() as CanvasRenderingContext2D;
  const W = 2048;
  const H = 1024;

  // Emerald green run-off perimeter matching santhidau-1..9.jpg
  ctx.fillStyle = "#30aa5f";
  ctx.fillRect(0, 0, W, H);

  const greenGrad = ctx.createLinearGradient(0, 0, 0, H);
  greenGrad.addColorStop(0, "rgba(255,255,255,0.08)");
  greenGrad.addColorStop(0.5, "rgba(0,0,0,0.03)");
  greenGrad.addColorStop(1, "rgba(255,255,255,0.06)");
  ctx.fillStyle = greenGrad;
  ctx.fillRect(0, 0, W, H);

  const padX = 148;
  const padY = 98;
  const cw = W - padX * 2;
  const ch = H - padY * 2;
  ctx.fillStyle = "#1994c8";
  ctx.fillRect(padX, padY, cw, ch);

  const courtGrad = ctx.createRadialGradient(W / 2, H / 2, 120, W / 2, H / 2, W * 0.55);
  courtGrad.addColorStop(0, "rgba(130,224,255,0.18)");
  courtGrad.addColorStop(1, "rgba(0,55,95,0.14)");
  ctx.fillStyle = courtGrad;
  ctx.fillRect(padX, padY, cw, ch);

  const strokeRect = (x: number, y: number, w: number, h: number, color: string, lw: number) => {
    ctx.strokeStyle = color;
    ctx.lineWidth = lw;
    ctx.strokeRect(x, y, w, h);
  };

  strokeRect(padX, padY, cw, ch, "#f8fafc", 9);

  ctx.strokeStyle = "#f8fafc";
  ctx.lineWidth = 8;
  ctx.beginPath();
  ctx.moveTo(W / 2, padY);
  ctx.lineTo(W / 2, padY + ch);
  ctx.stroke();

  ctx.strokeStyle = "#b9382e";
  ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.moveTo(W / 2, padY);
  ctx.lineTo(W / 2, padY + ch);
  ctx.stroke();

  ctx.strokeStyle = "#f8fafc";
  ctx.lineWidth = 7;
  ctx.beginPath();
  ctx.arc(W / 2, H / 2, 126, 0, Math.PI * 2);
  ctx.stroke();

  ctx.strokeStyle = "#c43f32";
  ctx.lineWidth = 5;
  ctx.beginPath();
  ctx.arc(W / 2, H / 2, 92, 0, Math.PI * 2);
  ctx.stroke();

  ctx.fillStyle = "#f8fafc";
  ctx.beginPath();
  ctx.arc(W / 2, H / 2, 10, 0, Math.PI * 2);
  ctx.fill();

  ctx.strokeStyle = "#f8fafc";
  ctx.lineWidth = 7;
  ctx.beginPath();
  ctx.arc(padX, H / 2, 238, -Math.PI / 2, Math.PI / 2);
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(padX + cw, H / 2, 238, Math.PI / 2, -Math.PI / 2);
  ctx.stroke();

  strokeRect(padX + 220, padY + 42, cw - 440, ch - 84, "#c94330", 5);
  strokeRect(padX, H / 2 - 110, 250, 220, "#c94330", 5);
  strokeRect(padX + cw - 250, H / 2 - 110, 250, 220, "#c94330", 5);
  ctx.strokeStyle = "#c94330";
  ctx.lineWidth = 6;
  ctx.beginPath();
  ctx.arc(padX + 250, H / 2, 82, -Math.PI / 2, Math.PI / 2);
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(padX + cw - 250, H / 2, 82, Math.PI / 2, -Math.PI / 2);
  ctx.stroke();

  const drawBadmintonCourt = (cx: number, cy: number, bw: number, bh: number) => {
    const x0 = cx - bw / 2;
    const y0 = cy - bh / 2;
    strokeRect(x0, y0, bw, bh, "#f5c43d", 5);
    ctx.strokeStyle = "#f5c43d";
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(x0, y0 + 24);
    ctx.lineTo(x0 + bw, y0 + 24);
    ctx.moveTo(x0, y0 + bh - 24);
    ctx.lineTo(x0 + bw, y0 + bh - 24);
    ctx.moveTo(cx, y0);
    ctx.lineTo(cx, y0 + bh);
    ctx.moveTo(cx - 88, y0);
    ctx.lineTo(cx - 88, y0 + bh);
    ctx.moveTo(cx + 88, y0);
    ctx.lineTo(cx + 88, y0 + bh);
    ctx.moveTo(x0, cy);
    ctx.lineTo(cx - 88, cy);
    ctx.moveTo(cx + 88, cy);
    ctx.lineTo(x0 + bw, cy);
    ctx.stroke();
  };

  drawBadmintonCourt(padX + 430, padY + 215, 580, 260);
  drawBadmintonCourt(padX + 430, padY + ch - 215, 580, 260);
  drawBadmintonCourt(padX + cw - 430, padY + 215, 580, 260);
  drawBadmintonCourt(padX + cw - 430, padY + ch - 215, 580, 260);

  tex.update();
  return tex;
}

export function createOutdoorBadmintonTexture(scene: Scene): DynamicTexture {
  const tex = new DynamicTexture("outdoorBadmintonTex", { width: 512, height: 1024 }, scene, true);
  const ctx = tex.getContext() as CanvasRenderingContext2D;
  ctx.fillStyle = "#149ad0";
  ctx.fillRect(0, 0, 512, 1024);

  ctx.fillStyle = "#29afe3";
  ctx.fillRect(42, 42, 428, 940);
  ctx.fillStyle = "#138ec2";
  ctx.fillRect(42, 340, 428, 344);

  ctx.strokeStyle = "#f8fafc";
  ctx.lineWidth = 9;
  ctx.strokeRect(42, 42, 428, 940);
  ctx.lineWidth = 6;
  ctx.beginPath();
  ctx.moveTo(42, 512);
  ctx.lineTo(470, 512);
  ctx.moveTo(84, 42);
  ctx.lineTo(84, 982);
  ctx.moveTo(428, 42);
  ctx.lineTo(428, 982);
  ctx.moveTo(42, 370);
  ctx.lineTo(470, 370);
  ctx.moveTo(42, 654);
  ctx.lineTo(470, 654);
  ctx.moveTo(256, 42);
  ctx.lineTo(256, 370);
  ctx.moveTo(256, 654);
  ctx.lineTo(256, 982);
  ctx.stroke();

  tex.update();
  return tex;
}

export function createSignTexture(
  scene: Scene,
  name: string,
  title: string,
  subtitle: string,
  bgHex: string,
  fgHex: string,
  borderHex: string
): DynamicTexture {
  const tex = new DynamicTexture(name, { width: 1024, height: 224 }, scene, true);
  const ctx = tex.getContext() as CanvasRenderingContext2D;

  ctx.fillStyle = bgHex;
  ctx.fillRect(0, 0, 1024, 224);

  ctx.strokeStyle = borderHex;
  ctx.lineWidth = 12;
  ctx.strokeRect(10, 10, 1004, 204);

  ctx.fillStyle = fgHex;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.font = subtitle ? "bold 56px Arial, sans-serif" : "bold 66px Arial, sans-serif";
  ctx.fillText(title, 512, subtitle ? 92 : 112);

  if (subtitle) {
    ctx.globalAlpha = 0.90;
    ctx.font = "600 30px Arial, sans-serif";
    ctx.fillText(subtitle, 512, 160);
    ctx.globalAlpha = 1;
  }

  tex.update();
  return tex;
}

/**
 * Crisp rectangular back-wall motto banner:
 * - Left: 5 interlocking athletics / Olympic rings (clear safe margin)
 * - Center: "TỰ TÔI NGÀY NÀO CŨNG TẬP" / "— HỒ CHÍ MINH —"
 * - Right: Rectangular Vietnamese national flag (3:2 ratio, red + golden 5-point star)
 * ZERO overlap between emblems and text!
 */
export function createSportsMottoBannerTexture(scene: Scene): DynamicTexture {
  const tex = new DynamicTexture("sportsMottoBanner", { width: 1536, height: 256 }, scene, true);
  const ctx = tex.getContext() as CanvasRenderingContext2D;

  // Clean crisp white canvas with classic double crimson-navy border
  ctx.fillStyle = "#f8fafc";
  ctx.fillRect(0, 0, 1536, 256);
  ctx.strokeStyle = "#b91c1c";
  ctx.lineWidth = 12;
  ctx.strokeRect(8, 8, 1520, 240);
  ctx.strokeStyle = "#1e3a8a";
  ctx.lineWidth = 4;
  ctx.strokeRect(20, 20, 1496, 216);

  // Subtle vertical dividers separating emblems from text zone
  ctx.strokeStyle = "rgba(30, 58, 138, 0.22)";
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(276, 46);
  ctx.lineTo(276, 210);
  ctx.moveTo(1254, 46);
  ctx.lineTo(1254, 210);
  ctx.stroke();

  // LEFT SAFE ZONE (x = 40..256): 5 interlocking athletics/Olympic rings
  const ringColors = ["#0284c7", "#eab308", "#1e293b", "#16a34a", "#dc2626"];
  const ringCoords = [
    [92, 108],
    [125, 144],
    [158, 108],
    [191, 144],
    [224, 108],
  ];
  ringCoords.forEach(([rx, ry], idx) => {
    ctx.strokeStyle = ringColors[idx];
    ctx.lineWidth = 7;
    ctx.beginPath();
    ctx.arc(rx, ry, 28, 0, Math.PI * 2);
    ctx.stroke();
  });

  // CENTER SAFE ZONE (x = 290..1240): Motto title + attribution
  ctx.fillStyle = "#b91c1c";
  ctx.font = "bold 54px Arial, sans-serif";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText("TỰ TÔI NGÀY NÀO CŨNG TẬP", 765, 104);

  ctx.fillStyle = "#1e3a8a";
  ctx.font = "bold 36px Arial, sans-serif";
  ctx.fillText("— HỒ CHÍ MINH —", 765, 168);

  // RIGHT SAFE ZONE (x = 1280..1490): Rectangular Vietnamese National Flag (3:2)
  const fx = 1282;
  const fy = 58;
  const fw = 204;
  const fh = 136;
  ctx.fillStyle = "#da251d";
  ctx.fillRect(fx, fy, fw, fh);
  ctx.strokeStyle = "#991b1b";
  ctx.lineWidth = 2;
  ctx.strokeRect(fx, fy, fw, fh);

  // Crisp 5-pointed yellow star centered on the flag
  const cx = fx + fw / 2;
  const cy = fy + fh / 2;
  const outerR = 40;
  const innerR = 15.5;
  ctx.fillStyle = "#ffff00";
  ctx.beginPath();
  for (let i = 0; i < 10; i++) {
    const r = i % 2 === 0 ? outerR : innerR;
    const angle = -Math.PI / 2 + (i * Math.PI) / 5;
    const px = cx + r * Math.cos(angle);
    const py = cy + r * Math.sin(angle);
    if (i === 0) ctx.moveTo(px, py);
    else ctx.lineTo(px, py);
  }
  ctx.closePath();
  ctx.fill();

  tex.update();
  return tex;
}

export function createUniformShirtTexture(
  scene: Scene,
  preset: UniformPresetId
): DynamicTexture {
  const tex = new DynamicTexture(`uniformShirt_${preset}`, { width: 512, height: 512 }, scene, true);
  const ctx = tex.getContext() as CanvasRenderingContext2D;

  if (preset === "navy_pe") {
    ctx.fillStyle = "#172540";
    ctx.fillRect(0, 0, 512, 512);
    ctx.fillStyle = "#0ea5e9";
    ctx.fillRect(0, 0, 512, 34);
    ctx.fillStyle = "#38bdf8";
    ctx.beginPath();
    ctx.moveTo(310, 128);
    ctx.lineTo(356, 128);
    ctx.lineTo(334, 168);
    ctx.closePath();
    ctx.fill();
    ctx.fillStyle = "#e2e8f0";
    ctx.font = "bold 18px Arial, sans-serif";
    ctx.fillText("VNU-HCM", 362, 152);
    ctx.fillStyle = "#cbd5e1";
    ctx.font = "bold 28px Arial, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("VNU-HCM", 128, 175);
  } else if (preset === "polo_v1") {
    ctx.fillStyle = "#f8fafc";
    ctx.fillRect(0, 0, 512, 512);
    ctx.fillStyle = "#0077d4";
    ctx.fillRect(0, 0, 512, 52);
    ctx.fillStyle = "#f8fafc";
    ctx.fillRect(0, 46, 512, 6);
    ctx.save();
    ctx.strokeStyle = "#10214a";
    ctx.lineWidth = 18;
    for (let i = 0; i < 5; i++) {
      ctx.beginPath();
      ctx.moveTo(35 + i * 32, 30);
      ctx.lineTo(135 + i * 32, 240);
      ctx.stroke();
    }
    ctx.restore();
    ctx.save();
    ctx.strokeStyle = "#0284c7";
    ctx.lineWidth = 18;
    for (let i = 0; i < 4; i++) {
      ctx.beginPath();
      ctx.moveTo(275 + i * 28, 490);
      ctx.lineTo(445 + i * 28, 330);
      ctx.stroke();
    }
    ctx.restore();
    ctx.fillStyle = "#0284c7";
    ctx.fillRect(310, 140, 40, 26);
    ctx.fillStyle = "#0f172a";
    ctx.font = "bold 20px Arial, sans-serif";
    ctx.fillText("VNU", 358, 160);
  } else {
    ctx.fillStyle = "#f8fafc";
    ctx.fillRect(0, 0, 512, 512);
    ctx.fillStyle = "#e2e8f0";
    ctx.fillRect(0, 0, 512, 42);
    ctx.fillStyle = "#1e3a8a";
    ctx.fillRect(0, 38, 512, 5);
    ctx.strokeStyle = "#1e2a4a";
    ctx.lineWidth = 20;
    for (let i = 0; i < 5; i++) {
      ctx.beginPath();
      ctx.moveTo(10 + i * 32, 280);
      ctx.lineTo(135 + i * 32, 500);
      ctx.stroke();
    }
    ctx.strokeStyle = "#0ea5e9";
    ctx.lineWidth = 20;
    for (let i = 0; i < 4; i++) {
      ctx.beginPath();
      ctx.moveTo(310 + i * 30, 500);
      ctx.lineTo(475 + i * 30, 320);
      ctx.stroke();
    }
    ctx.fillStyle = "#0284c7";
    ctx.fillRect(305, 138, 42, 28);
    ctx.fillStyle = "#1e293b";
    ctx.font = "bold 20px Arial, sans-serif";
    ctx.fillText("USSH", 356, 158);
  }

  tex.update();
  return tex;
}

export function createSunnySkyTexture(scene: Scene): DynamicTexture {
  const tex = new DynamicTexture("sunnySkyTex", { width: 1024, height: 512 }, scene, true);
  const ctx = tex.getContext() as CanvasRenderingContext2D;

  // Crisp tropical daylight vertical gradient (zenith -> horizon -> soft ground haze)
  const grad = ctx.createLinearGradient(0, 0, 0, 512);
  grad.addColorStop(0.0, "#1c67c4");
  grad.addColorStop(0.24, "#4fa7ee");
  grad.addColorStop(0.46, "#b4e1ff");
  grad.addColorStop(0.52, "#e4f4ff");
  grad.addColorStop(0.65, "#d2ecf0");
  grad.addColorStop(1.0, "#bddcc8");
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 1024, 512);

  // Subtle warm golden glow on the sunlit horizon
  const glow = ctx.createRadialGradient(690, 165, 16, 690, 165, 290);
  glow.addColorStop(0.0, "rgba(255, 250, 224, 0.72)");
  glow.addColorStop(0.35, "rgba(255, 240, 195, 0.28)");
  glow.addColorStop(1.0, "rgba(255, 240, 195, 0.0)");
  ctx.fillStyle = glow;
  ctx.fillRect(0, 0, 1024, 512);

  tex.update();
  return tex;
}

export function createUniformPantsTexture(scene: Scene): DynamicTexture {
  const tex = new DynamicTexture("uniformPantsTex", { width: 256, height: 512 }, scene, true);
  const ctx = tex.getContext() as CanvasRenderingContext2D;
  ctx.fillStyle = "#192138";
  ctx.fillRect(0, 0, 256, 512);
  ctx.fillStyle = "#00aeef";
  ctx.fillRect(10, 280, 26, 232);
  ctx.fillRect(220, 280, 26, 232);
  ctx.fillStyle = "#f8fafc";
  ctx.fillRect(42, 290, 12, 222);
  ctx.fillRect(202, 290, 12, 222);
  tex.update();
  return tex;
}
