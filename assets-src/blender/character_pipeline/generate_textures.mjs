/**
 * Generates crisp PBR albedo textures for USSH student characters (v9 — Complete Redesign).
 * Embeds the USER'S REAL VNU-HCM logo files from HinhanhgameUSSH/:
 *   - logo_vnu.png      (white bg PNG -> contrast-boosted & multiplied onto white polo)
 *   - VNUHCM_logo.svg   (actually WebP with alpha -> placed on navy PE shirt)
 *
 * Key v9 fixes:
 *   - tex_skin_male.png & tex_skin_female.png: ONE clean pair of softly feathered
 *     eyebrows painted at exact measured brow-ridge UV coordinates (v: 0.72..0.79,
 *     u: 0.14..0.44 & 0.56..0.86) — eliminates stacked double eyebrows!
 *   - Soft delicate upper-lash swatch (no heavy black bar on FS 28).
 *   - Natural feathered outer-lip tint at exact measured coords (512, 700).
 *   - tex_polo_blue_collar.png: sharper contrast-boosted real logo_vnu.png.
 *   - tex_accent_atlas.png: sleek collar trim matching HinhanhgameUSSH/dongphuc-ao2.jpg
 *     (USSH blue + crisp thin white stripe + thin navy/blue border).
 *   - tex_pants_navy.png: uniform athletic navy (no dark waistband strip) + exact
 *     lower outer-leg sky-blue + white vertical stripe matching dongphuc-quan.jpg.
 */

import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright-core");

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "..", "..", "..");
const REFS_DIR = path.join(REPO_ROOT, "HinhanhgameUSSH");
const OUT_DIR = path.resolve(__dirname, "..", "textures");
const CHROME_PATH = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";

fs.mkdirSync(OUT_DIR, { recursive: true });

const logoWhiteDataUri =
  "data:image/png;base64," +
  fs.readFileSync(path.join(REFS_DIR, "logo_vnu.png")).toString("base64");

const logoAlphaDataUri =
  "data:image/webp;base64," +
  fs.readFileSync(path.join(REFS_DIR, "VNUHCM_logo.svg")).toString("base64");

function renderPoloHtml() {
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    html,body{margin:0;padding:0;width:1024px;height:1024px;overflow:hidden;background:#F5F7FA;}
  </style></head><body><canvas id="c" width="1024" height="1024"></canvas><script>
  window.__ready = (async () => {
    const ctx = document.getElementById('c').getContext('2d');
    ctx.fillStyle = '#F5F7FA';
    ctx.fillRect(0, 0, 1024, 1024);

    // Subtle cotton pique micro-weave
    ctx.fillStyle = 'rgba(28, 52, 92, 0.016)';
    for (let y = 0; y < 1024; y += 6) {
      for (let x = ((y / 6) % 2) * 3; x < 1024; x += 6) ctx.fillRect(x, y, 2, 2);
    }

    // ---- LEFT HALF (0..512): FRONT TORSO ----
    ctx.save();
    ctx.beginPath(); ctx.rect(0, 0, 512, 1024); ctx.clip();

    const fg = ctx.createLinearGradient(0, 0, 512, 0);
    fg.addColorStop(0.0, 'rgba(110,130,170,0.07)');
    fg.addColorStop(0.22, 'rgba(110,130,170,0)');
    fg.addColorStop(0.78, 'rgba(110,130,170,0)');
    fg.addColorStop(1.0, 'rgba(110,130,170,0.07)');
    ctx.fillStyle = fg; ctx.fillRect(0, 0, 512, 1024);

    // Crisp double-stitch hem along bottom edge
    ctx.strokeStyle = 'rgba(110,126,154,0.28)';
    ctx.lineWidth = 2.5;
    ctx.setLineDash([10, 6]);
    ctx.beginPath(); ctx.moveTo(0, 980); ctx.lineTo(512, 980); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(0, 994); ctx.lineTo(512, 994); ctx.stroke();
    ctx.setLineDash([]);

    // 5 diagonal navy stripes on wearer's right chest (viewer left), matching dongphuc-ao.jpg
    ctx.fillStyle = '#152A4D';
    const navyStripes = [
      [[0, 60], [28, 48], [94, 412], [68, 392]],
      [[38, 42], [66, 30], [134, 444], [108, 422]],
      [[76, 26], [104, 16], [174, 474], [148, 452]],
      [[114, 14], [142, 6], [212, 498], [186, 476]],
      [[154, 6], [180, 0], [248, 518], [222, 496]],
    ];
    for (const p of navyStripes) {
      ctx.beginPath();
      ctx.moveTo(p[0][0], p[0][1]);
      ctx.lineTo(p[1][0], p[1][1]);
      ctx.quadraticCurveTo((p[1][0]+p[2][0])*0.45, (p[1][1]+p[2][1])*0.58, p[2][0], p[2][1]);
      ctx.lineTo(p[3][0], p[3][1]);
      ctx.quadraticCurveTo((p[3][0]+p[0][0])*0.43, (p[3][1]+p[0][1])*0.58, p[0][0], p[0][1]);
      ctx.closePath();
      ctx.fill();
    }

    // 5 diagonal sky-blue stripes rising from lower left hem
    ctx.fillStyle = '#1EA5E4';
    for (let i = 0; i < 5; i++) {
      const yStart = 908 - i * 62;
      const xEnd = 266 + i * 42;
      const yEnd = 760 - i * 50;
      const thick = 26 - i * 2;
      ctx.beginPath();
      ctx.moveTo(516, yStart);
      ctx.lineTo(516, yStart - thick);
      ctx.lineTo(xEnd + 6, yEnd - thick * 0.72);
      ctx.quadraticCurveTo(xEnd - 18, yEnd - thick * 0.3, xEnd - 6, yEnd + 4);
      ctx.closePath();
      ctx.fill();
    }

    // REAL VNU-HCM logo on wearer's LEFT chest (viewer right), contrast-boosted!
    const logoImg = new Image();
    logoImg.src = ${JSON.stringify(logoWhiteDataUri)};
    await new Promise((res, rej) => { logoImg.onload = res; logoImg.onerror = rej; });
    ctx.save();
    ctx.globalCompositeOperation = 'multiply';
    ctx.filter = 'contrast(1.26) saturate(1.20)';
    const lw = 136;
    const lh = lw * (logoImg.naturalHeight / logoImg.naturalWidth);
    ctx.drawImage(logoImg, 274, 276, lw, lh);
    ctx.restore();
    ctx.restore();

    // ---- RIGHT HALF (512..1024): BACK TORSO ----
    ctx.save();
    ctx.beginPath(); ctx.rect(512, 0, 512, 1024); ctx.clip();
    const bg = ctx.createLinearGradient(512, 0, 1024, 0);
    bg.addColorStop(0.0, 'rgba(110,130,170,0.07)');
    bg.addColorStop(0.22, 'rgba(110,130,170,0)');
    bg.addColorStop(0.78, 'rgba(110,130,170,0)');
    bg.addColorStop(1.0, 'rgba(110,130,170,0.07)');
    ctx.fillStyle = bg; ctx.fillRect(512, 0, 512, 1024);

    ctx.strokeStyle = 'rgba(110,126,154,0.28)';
    ctx.lineWidth = 2.5;
    ctx.setLineDash([10, 6]);
    ctx.beginPath(); ctx.moveTo(512, 980); ctx.lineTo(1024, 980); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(512, 994); ctx.lineTo(1024, 994); ctx.stroke();
    ctx.setLineDash([]);

    ctx.fillStyle = '#152A4D';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.font = '800 36px "Segoe UI", Arial, sans-serif';
    ctx.fillText('ĐẠI HỌC QUỐC GIA', 768, 286);
    ctx.font = '800 32px "Segoe UI", Arial, sans-serif';
    ctx.fillText('TP. HỒ CHÍ MINH', 768, 338);
    ctx.fillStyle = '#2B74C7';
    ctx.fillRect(684, 370, 168, 5);
    ctx.fillStyle = '#1EA5E4';
    ctx.fillRect(732, 380, 72, 4);
    ctx.restore();
  })();
  </script></body></html>`;
}

function renderPoloWhiteHtml() {
  // White VNU-HCM polo matching HinhanhgameUSSH/dongphuc-ao2.jpg with real logo_vnu.png
  // and minimalist subtle diagonal side accents.
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    html,body{margin:0;padding:0;width:1024px;height:1024px;overflow:hidden;background:#F6F8FB;}
  </style></head><body><canvas id="c" width="1024" height="1024"></canvas><script>
  window.__ready = (async () => {
    const ctx = document.getElementById('c').getContext('2d');
    ctx.fillStyle = '#F6F8FB';
    ctx.fillRect(0, 0, 1024, 1024);

    // Subtle cotton pique micro-weave
    ctx.fillStyle = 'rgba(28, 52, 92, 0.015)';
    for (let y = 0; y < 1024; y += 6) {
      for (let x = ((y / 6) % 2) * 3; x < 1024; x += 6) ctx.fillRect(x, y, 2, 2);
    }

    // ---- LEFT HALF (0..512): FRONT TORSO ----
    ctx.save();
    ctx.beginPath(); ctx.rect(0, 0, 512, 1024); ctx.clip();

    const fg = ctx.createLinearGradient(0, 0, 512, 0);
    fg.addColorStop(0.0, 'rgba(110,130,170,0.06)');
    fg.addColorStop(0.22, 'rgba(110,130,170,0)');
    fg.addColorStop(0.78, 'rgba(110,130,170,0)');
    fg.addColorStop(1.0, 'rgba(110,130,170,0.06)');
    ctx.fillStyle = fg; ctx.fillRect(0, 0, 512, 1024);

    // Crisp double-stitch hem along bottom edge
    ctx.strokeStyle = 'rgba(110,126,154,0.26)';
    ctx.lineWidth = 2.5;
    ctx.setLineDash([10, 6]);
    ctx.beginPath(); ctx.moveTo(0, 980); ctx.lineTo(512, 980); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(0, 994); ctx.lineTo(512, 994); ctx.stroke();
    ctx.setLineDash([]);

    // Subtle minimalist diagonal side accents (light sky & soft navy-slate)
    ctx.fillStyle = 'rgba(30, 165, 228, 0.72)';
    for (let i = 0; i < 3; i++) {
      const y0 = 860 - i * 56;
      const t = 18 - i * 2;
      ctx.beginPath();
      ctx.moveTo(0, y0);
      ctx.lineTo(0, y0 - t);
      ctx.lineTo(138 - i * 24, y0 - 110 - t);
      ctx.lineTo(138 - i * 24, y0 - 110);
      ctx.closePath();
      ctx.fill();
    }
    ctx.fillStyle = 'rgba(21, 42, 77, 0.55)';
    for (let i = 0; i < 2; i++) {
      const y0 = 900 - i * 52;
      const t = 14 - i * 2;
      ctx.beginPath();
      ctx.moveTo(516, y0);
      ctx.lineTo(516, y0 - t);
      ctx.lineTo(392 + i * 24, y0 - 104 - t);
      ctx.lineTo(392 + i * 24, y0 - 104);
      ctx.closePath();
      ctx.fill();
    }

    // REAL VNU-HCM logo on wearer's LEFT chest (viewer right)
    const logoImg = new Image();
    logoImg.src = ${JSON.stringify(logoWhiteDataUri)};
    await new Promise((res, rej) => { logoImg.onload = res; logoImg.onerror = rej; });
    ctx.save();
    ctx.globalCompositeOperation = 'multiply';
    ctx.filter = 'contrast(1.26) saturate(1.20)';
    const lw = 136;
    const lh = lw * (logoImg.naturalHeight / logoImg.naturalWidth);
    ctx.drawImage(logoImg, 274, 276, lw, lh);
    ctx.restore();
    ctx.restore();

    // ---- RIGHT HALF (512..1024): BACK TORSO ----
    ctx.save();
    ctx.beginPath(); ctx.rect(512, 0, 512, 1024); ctx.clip();
    const bg = ctx.createLinearGradient(512, 0, 1024, 0);
    bg.addColorStop(0.0, 'rgba(110,130,170,0.06)');
    bg.addColorStop(0.22, 'rgba(110,130,170,0)');
    bg.addColorStop(0.78, 'rgba(110,130,170,0)');
    bg.addColorStop(1.0, 'rgba(110,130,170,0.06)');
    ctx.fillStyle = bg; ctx.fillRect(512, 0, 512, 1024);

    ctx.strokeStyle = 'rgba(110,126,154,0.26)';
    ctx.lineWidth = 2.5;
    ctx.setLineDash([10, 6]);
    ctx.beginPath(); ctx.moveTo(512, 980); ctx.lineTo(1024, 980); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(512, 994); ctx.lineTo(1024, 994); ctx.stroke();
    ctx.setLineDash([]);

    ctx.fillStyle = '#152A4D';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.font = '800 36px "Segoe UI", Arial, sans-serif';
    ctx.fillText('ĐẠI HỌC QUỐC GIA', 768, 286);
    ctx.font = '800 32px "Segoe UI", Arial, sans-serif';
    ctx.fillText('TP. HỒ CHÍ MINH', 768, 338);
    ctx.fillStyle = '#2B74C7';
    ctx.fillRect(684, 370, 168, 5);
    ctx.fillStyle = '#1EA5E4';
    ctx.fillRect(732, 380, 72, 4);
    ctx.restore();
  })();
  </script></body></html>`;
}

function renderPeNavyHtml() {
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    html,body{margin:0;padding:0;width:1024px;height:1024px;overflow:hidden;background:#1A2233;}
  </style></head><body><canvas id="c" width="1024" height="1024"></canvas><script>
  window.__ready = (async () => {
    const ctx = document.getElementById('c').getContext('2d');
    ctx.fillStyle = '#1A2233';
    ctx.fillRect(0, 0, 1024, 1024);
    ctx.save();
    ctx.beginPath(); ctx.rect(0, 0, 512, 1024); ctx.clip();
    const logoAlpha = new Image();
    logoAlpha.src = ${JSON.stringify(logoAlphaDataUri)};
    await new Promise((res, rej) => { logoAlpha.onload = res; logoAlpha.onerror = rej; });
    const lw = 86, lh = lw * (logoAlpha.naturalHeight / logoAlpha.naturalWidth);
    ctx.drawImage(logoAlpha, 294, 272, lw, lh);
    ctx.fillStyle = '#F5F7FA';
    ctx.font = '800 17px "Segoe UI", Arial, sans-serif';
    ctx.fillText('ĐẠI HỌC', 386, 290);
    ctx.fillText('QUỐC GIA', 386, 308);
    ctx.font = '700 12px "Segoe UI", Arial, sans-serif';
    ctx.fillText('TP. HỒ CHÍ MINH', 386, 324);
    ctx.restore();
    ctx.fillStyle = '#F5F7FA';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.font = '800 36px "Segoe UI", Arial, sans-serif';
    ctx.fillText('ĐẠI HỌC QUỐC GIA', 768, 286);
    ctx.font = '800 32px "Segoe UI", Arial, sans-serif';
    ctx.fillText('TP. HỒ CHÍ MINH', 768, 338);
  })();
  </script></body></html>`;
}

function renderPantsHtml() {
  // Uniform #1E2B46 athletic navy + lower outer-leg sky-blue & thin white double stripe
  // directly matching HinhanhgameUSSH/dongphuc-quan.jpg (NO dark waistband belt!).
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    html,body{margin:0;padding:0;width:1024px;height:1024px;overflow:hidden;background:#1E2B46;}
  </style></head><body><canvas id="c" width="1024" height="1024"></canvas><script>
  const ctx = document.getElementById('c').getContext('2d');
  ctx.fillStyle = '#1E2B46';
  ctx.fillRect(0, 0, 1024, 1024);

  // Subtle athletic tricot knit texture
  ctx.fillStyle = 'rgba(255,255,255,0.022)';
  for (let x = 0; x < 1024; x += 4) ctx.fillRect(x, 0, 1, 1024);
  ctx.fillStyle = 'rgba(8,14,26,0.045)';
  for (let y = 0; y < 1024; y += 8) ctx.fillRect(0, y, 1024, 2);

  // Clean ankle hem stitch
  ctx.strokeStyle = 'rgba(130, 160, 210, 0.24)';
  ctx.lineWidth = 3;
  ctx.setLineDash([12, 8]);
  ctx.beginPath(); ctx.moveTo(0, 992); ctx.lineTo(1024, 992); ctx.stroke();
  ctx.setLineDash([]);

  // Lower outer-leg sky-blue + white vertical stripe centered at u = 0.5 (x = 512)
  ctx.fillStyle = '#1EA5E4';
  ctx.beginPath();
  ctx.moveTo(432, 480); ctx.lineTo(506, 512); ctx.lineTo(506, 1024); ctx.lineTo(432, 1024);
  ctx.closePath(); ctx.fill();

  ctx.fillStyle = '#F5F7FA';
  ctx.beginPath();
  ctx.moveTo(526, 520); ctx.lineTo(560, 534); ctx.lineTo(560, 1024); ctx.lineTo(526, 1024);
  ctx.closePath(); ctx.fill();

  ctx.fillStyle = '#F5F7FA';
  ctx.beginPath();
  ctx.moveTo(574, 540); ctx.lineTo(594, 548); ctx.lineTo(594, 1024); ctx.lineTo(574, 1024);
  ctx.closePath(); ctx.fill();
  </script></body></html>`;
}

function renderEyeHtml() {
  // Radial eye map matched to un-decimated native sculpted Eye FS 52/53/358
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    html,body{margin:0;padding:0;width:512px;height:512px;overflow:hidden;background:#FAF8F5;}
  </style></head><body><canvas id="c" width="512" height="512"></canvas><script>
  const ctx = document.getElementById('c').getContext('2d');
  const cx = 256, cy = 256;

  ctx.fillStyle = '#F9F7F4';
  ctx.fillRect(0, 0, 512, 512);

  const scl = ctx.createRadialGradient(cx, cy, 115, cx, cy, 256);
  scl.addColorStop(0.0, 'rgba(255,255,255,0)');
  scl.addColorStop(0.68, 'rgba(170,185,210,0.05)');
  scl.addColorStop(1.0, 'rgba(122,143,184,0.16)');
  ctx.fillStyle = scl; ctx.fillRect(0, 0, 512, 512);

  const ir = 228;
  const limbal = ctx.createRadialGradient(cx, cy, ir * 0.72, cx, cy, ir);
  limbal.addColorStop(0.0, '#5A351D');
  limbal.addColorStop(0.80, '#2F190D');
  limbal.addColorStop(1.0, '#160B06');
  ctx.beginPath(); ctx.arc(cx, cy, ir, 0, Math.PI * 2);
  ctx.fillStyle = limbal; ctx.fill();

  const irisGrad = ctx.createRadialGradient(cx, cy - 14, ir * 0.16, cx, cy, ir * 0.92);
  irisGrad.addColorStop(0.0, '#261309');
  irisGrad.addColorStop(0.38, '#663B20');
  irisGrad.addColorStop(0.74, '#9B5F32');
  irisGrad.addColorStop(1.0, '#3C2212');
  ctx.beginPath(); ctx.arc(cx, cy, ir * 0.92, 0, Math.PI * 2);
  ctx.fillStyle = irisGrad; ctx.fill();

  const glow = ctx.createRadialGradient(cx, cy + 88, 12, cx, cy + 88, 128);
  glow.addColorStop(0.0, 'rgba(250, 194, 120, 0.56)');
  glow.addColorStop(0.6, 'rgba(218, 140, 72, 0.22)');
  glow.addColorStop(1.0, 'rgba(218, 140, 72, 0)');
  ctx.beginPath(); ctx.arc(cx, cy, ir * 0.90, 0, Math.PI * 2);
  ctx.fillStyle = glow; ctx.fill();

  ctx.save();
  ctx.translate(cx, cy);
  for (let i = 0; i < 64; i++) {
    const a = (i / 64) * Math.PI * 2;
    ctx.strokeStyle = i % 2 === 0 ? 'rgba(255, 206, 152, 0.15)' : 'rgba(20, 10, 4, 0.18)';
    ctx.lineWidth = 3.0;
    ctx.beginPath();
    ctx.moveTo(Math.cos(a) * 86, Math.sin(a) * 86);
    ctx.lineTo(Math.cos(a) * 198, Math.sin(a) * 198);
    ctx.stroke();
  }
  ctx.restore();

  ctx.beginPath(); ctx.arc(cx, cy, 98, 0, Math.PI * 2);
  ctx.fillStyle = '#0D0806'; ctx.fill();

  // Dual crisp Pixar catchlights
  ctx.save();
  ctx.translate(cx - 72, cy - 72);
  ctx.rotate(-0.48);
  ctx.beginPath(); ctx.ellipse(0, 0, 44, 31, 0, 0, Math.PI * 2);
  ctx.fillStyle = '#FFFFFF'; ctx.fill();
  ctx.restore();

  ctx.beginPath(); ctx.arc(cx + 68, cy + 68, 19, 0, Math.PI * 2);
  ctx.fillStyle = 'rgba(255,255,255,0.95)'; ctx.fill();

  ctx.beginPath(); ctx.arc(cx + 98, cy - 78, 11, 0, Math.PI * 2);
  ctx.fillStyle = 'rgba(235, 245, 255, 0.72)'; ctx.fill();
  </script></body></html>`;
}

function renderSkinHtml(isFemale) {
  // Top 84% (y: 0..860 => Blender v: 0.16..1.0): continuous warm face map with
  //   - ONE softly feathered pair of natural eyebrows aligned to measured brow-ridge UVs:
  //       Female: u=[0.57..0.82] & [0.18..0.43], v=[0.73..0.79] -> y ≈ 220..258
  //       Male:   u=[0.56..0.83] & [0.17..0.44], v=[0.72..0.78] -> y ≈ 232..268
  //   - Gentle coral cheek blush & nose tip warmth
  //   - Natural feathered outer lip blush centered at (512, 700)
  // Bottom 16% (y: 860..1024 => Blender v: 0.0..0.16): clean utility swatches:
  //   [0..256]    -> inner lip (#C25F5B / #B3675E)
  //   [256..512]  -> delicate 1-ring upper lash rim (#3D2923 Female, #5A4136 Male)
  //   [512..768]  -> mouth interior (#6E3834)
  //   [768..1024] -> pure uniform peach skin (neck, ears, arms, hands)
  const baseHex = isFemale ? "#F5CCB0" : "#EDC09C";
  const blushAlpha = isFemale ? 0.34 : 0.18;
  const lipHex = isFemale ? "#C25F5B" : "#B3675E";
  const lashHex = isFemale ? "#3D2923" : "#5A4136";
  const browColor = isFemale ? "46, 33, 28" : "38, 27, 22";
  const browAlpha = isFemale ? 0.88 : 0.90;
  const browYBase = isFemale ? 260 : 270;
  const browPeak = isFemale ? 242 : 254;
  const browThick = isFemale ? 22 : 29;
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    html,body{margin:0;padding:0;width:1024px;height:1024px;overflow:hidden;background:${baseHex};}
  </style></head><body><canvas id="c" width="1024" height="1024"></canvas><script>
  const ctx = document.getElementById('c').getContext('2d');
  ctx.fillStyle = '${baseHex}';
  ctx.fillRect(0, 0, 1024, 1024);

  function softSpot(x, y, rx, ry, rgb, a) {
    ctx.save(); ctx.translate(x, y); ctx.scale(rx, ry);
    const g = ctx.createRadialGradient(0, 0, 0, 0, 0, 1);
    g.addColorStop(0.0, 'rgba(' + rgb + ',' + a + ')');
    g.addColorStop(0.55, 'rgba(' + rgb + ',' + (a * 0.42) + ')');
    g.addColorStop(1.0, 'rgba(' + rgb + ',0)');
    ctx.fillStyle = g;
    ctx.beginPath(); ctx.arc(0, 0, 1, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
  }

  function drawBrow(dir) {
    // dir = +1 (right half, u>0.5) or -1 (left half, u<0.5)
    // Soft feathered tapered eyebrow stroke following measured brow-ridge UV
    const x0 = 512 + dir * 74;
    const xPeak = 512 + dir * 188;
    const xTail = 512 + dir * 314;
    const y0 = ${browYBase};
    const yPeak = ${browPeak};
    const yTail = ${browYBase + (isFemale ? 7 : 9)};
    const steps = 64;
    for (let i = 0; i <= steps; i++) {
      const t = i / steps;
      const it = 1 - t;
      const x = it * it * x0 + 2 * it * t * xPeak + t * t * xTail;
      const y = it * it * y0 + 2 * it * t * yPeak + t * t * yTail;
      // Gently fuller inner head tapering gracefully to soft outer tail
      const taper = t < 0.14
        ? (0.55 + 0.45 * (t / 0.14))
        : (t < 0.58 ? 1.0 : Math.max(0.24, 1.0 - ((t - 0.58) / 0.42) * 0.78));
      const rY = ${browThick} * 0.54 * taper;
      const rX = ${browThick} * 0.85;
      softSpot(x, y, rX, rY, '${browColor}', ${browAlpha} * 0.30 * (0.65 + 0.35 * taper));
    }
    // Crisp soft center spine for clear readability at gameplay distance
    ctx.save();
    ctx.strokeStyle = 'rgba(${browColor}, ${browAlpha * 0.72})';
    ctx.lineCap = 'round';
    ctx.lineWidth = ${browThick * 0.58};
    ctx.filter = 'blur(3.5px)';
    ctx.beginPath();
    ctx.moveTo(x0, y0);
    ctx.quadraticCurveTo(xPeak, yPeak, xTail, yTail);
    ctx.stroke();
    ctx.restore();
  }

  // Subtle forehead warmth
  softSpot(512, 165, 240, 110, '255, 236, 218', 0.18);

  // Soft cheek blush & nose tip warmth
  softSpot(245, 505, 145, 92, '236, 122, 114', ${blushAlpha});
  softSpot(779, 505, 145, 92, '236, 122, 114', ${blushAlpha});
  softSpot(512, 515, 76, 52, '230, 126, 112', ${isFemale ? 0.22 : 0.16});

  // Soft feathered outer lip blush aligned to measured lip UV (u: 0.38..0.62, v: 0.29..0.35)
  const lipRgb = ${isFemale ? "'214, 100, 96'" : "'194, 114, 104'"};
  const lipA = ${isFemale ? "0.56" : "0.32"};
  softSpot(512, 700, 112, 21, lipRgb, lipA);
  softSpot(484, 687, 45, 12, lipRgb, lipA * 0.68);
  softSpot(540, 687, 45, 12, lipRgb, lipA * 0.68);
  softSpot(512, 714, 66, 13, lipRgb, lipA * 0.52);
  softSpot(512, 699, 96, 4, '142, 68, 66', ${isFemale ? 0.28 : 0.22});

  // Under-chin gentle warmth
  softSpot(512, 774, 196, 56, '196, 130, 104', 0.13);

  // ONE clean pair of integrated stylized eyebrows!
  drawBrow(1);
  drawBrow(-1);

  // Bottom utility swatches (y: 860..1024)
  ctx.fillStyle = '${lipHex}';
  ctx.fillRect(0, 860, 256, 164);

  ctx.fillStyle = '${lashHex}';
  ctx.fillRect(256, 860, 256, 164);

  ctx.fillStyle = '#6E3834';
  ctx.fillRect(512, 860, 256, 164);

  ctx.fillStyle = '${baseHex}';
  ctx.fillRect(768, 860, 256, 164);
  </script></body></html>`;
}

function renderAccentAtlasHtml() {
  // Matches HinhanhgameUSSH/dongphuc-ao2.jpg collar & cuff trim:
  //   Q1 (top-left, y:0..256 => Blender v:0.5..1.0): USSH Blue + thin white + thin navy edge
  //   Q2 (top-right): Sky Teal
  //   Q3 (bottom-left): Clean White (buttons / shoelaces)
  //   Q4 (bottom-right): Deep Navy
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    html,body{margin:0;padding:0;width:512px;height:512px;overflow:hidden;background:#2B74C7;}
  </style></head><body><canvas id="c" width="512" height="512"></canvas><script>
  const ctx = document.getElementById('c').getContext('2d');
  ctx.fillStyle = '#2B74C7';
  ctx.fillRect(0, 0, 256, 256);
  ctx.fillStyle = 'rgba(255,255,255,0.032)';
  for (let y = 0; y < 256; y += 6) ctx.fillRect(0, y, 256, 2);
  // Outer border trim (matching dongphuc-ao2.jpg)
  ctx.fillStyle = '#F5F7FA'; ctx.fillRect(0, 218, 256, 12);
  ctx.fillStyle = '#1A2B4C'; ctx.fillRect(0, 230, 256, 12);
  ctx.fillStyle = '#2B74C7'; ctx.fillRect(0, 242, 256, 14);

  ctx.fillStyle = '#1EA5E4';
  ctx.fillRect(256, 0, 256, 256);

  ctx.fillStyle = '#F5F7FA';
  ctx.fillRect(0, 256, 256, 256);

  ctx.fillStyle = '#1A2B4C';
  ctx.fillRect(256, 256, 256, 256);
  </script></body></html>`;
}

function renderAccentWhiteHtml() {
  // Clean white collar trim with crisp thin USSH blue + sky teal border
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    html,body{margin:0;padding:0;width:512px;height:512px;overflow:hidden;background:#F5F7FA;}
  </style></head><body><canvas id="c" width="512" height="512"></canvas><script>
  const ctx = document.getElementById('c').getContext('2d');
  ctx.fillStyle = '#F5F7FA';
  ctx.fillRect(0, 0, 256, 256);
  ctx.fillStyle = 'rgba(28,52,92,0.025)';
  for (let y = 0; y < 256; y += 6) ctx.fillRect(0, y, 256, 2);
  ctx.fillStyle = '#1EA5E4'; ctx.fillRect(0, 224, 256, 10);
  ctx.fillStyle = '#2B74C7'; ctx.fillRect(0, 234, 256, 12);
  ctx.fillStyle = '#F5F7FA'; ctx.fillRect(0, 246, 256, 10);

  ctx.fillStyle = '#1EA5E4'; ctx.fillRect(256, 0, 256, 256);
  ctx.fillStyle = '#F5F7FA'; ctx.fillRect(0, 256, 256, 256);
  ctx.fillStyle = '#1A2B4C'; ctx.fillRect(256, 256, 256, 256);
  </script></body></html>`;
}

function renderAccentNavyHtml() {
  // Sporty navy collar trim with white + sky teal edge for PE Navy uniform
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    html,body{margin:0;padding:0;width:512px;height:512px;overflow:hidden;background:#1A2233;}
  </style></head><body><canvas id="c" width="512" height="512"></canvas><script>
  const ctx = document.getElementById('c').getContext('2d');
  ctx.fillStyle = '#1A2233';
  ctx.fillRect(0, 0, 256, 256);
  ctx.fillStyle = 'rgba(255,255,255,0.03)';
  for (let y = 0; y < 256; y += 6) ctx.fillRect(0, y, 256, 2);
  ctx.fillStyle = '#F5F7FA'; ctx.fillRect(0, 220, 256, 10);
  ctx.fillStyle = '#1EA5E4'; ctx.fillRect(0, 230, 256, 12);
  ctx.fillStyle = '#1A2233'; ctx.fillRect(0, 242, 256, 14);

  ctx.fillStyle = '#1EA5E4'; ctx.fillRect(256, 0, 256, 256);
  ctx.fillStyle = '#F5F7FA'; ctx.fillRect(0, 256, 256, 256);
  ctx.fillStyle = '#1A2B4C'; ctx.fillRect(256, 256, 256, 256);
  </script></body></html>`;
}

function renderShoesAtlasHtml() {
  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>
    html,body{margin:0;padding:0;width:512px;height:512px;overflow:hidden;background:#F3F5F8;}
  </style></head><body><canvas id="c" width="512" height="512"></canvas><script>
  const ctx = document.getElementById('c').getContext('2d');
  ctx.fillStyle = '#F3F5F8';
  ctx.fillRect(0, 0, 256, 256);
  ctx.fillStyle = '#2B74C7';
  ctx.beginPath();
  ctx.moveTo(0, 168); ctx.quadraticCurveTo(128, 122, 256, 146);
  ctx.lineTo(256, 178); ctx.quadraticCurveTo(128, 154, 0, 196);
  ctx.closePath(); ctx.fill();
  ctx.fillStyle = '#1EA5E4';
  ctx.beginPath();
  ctx.moveTo(0, 196); ctx.quadraticCurveTo(128, 156, 256, 178);
  ctx.lineTo(256, 194); ctx.quadraticCurveTo(128, 172, 0, 210);
  ctx.closePath(); ctx.fill();

  ctx.fillStyle = '#2B74C7'; ctx.fillRect(256, 0, 256, 256);
  ctx.fillStyle = '#1A2B4C'; ctx.fillRect(256, 196, 256, 60);

  ctx.fillStyle = '#EFECE6'; ctx.fillRect(0, 256, 256, 256);
  ctx.fillStyle = '#CBD3DE'; ctx.fillRect(0, 316, 256, 12);
  ctx.fillStyle = '#2B74C7'; ctx.fillRect(0, 336, 256, 12);

  ctx.fillStyle = '#8C98AC'; ctx.fillRect(256, 256, 256, 256);
  ctx.fillStyle = '#6E7C94';
  for (let y = 264; y < 512; y += 22) ctx.fillRect(256, y, 256, 8);
  </script></body></html>`;
}

async function main() {
  const browser = await chromium.launch({
    executablePath: CHROME_PATH,
    headless: true,
    args: ["--no-sandbox", "--disable-gpu"],
  });
  const jobs = [
    { name: "tex_polo_blue_collar.png", w: 1024, h: 1024, html: renderPoloHtml(), waitReady: true },
    { name: "tex_polo_white_collar.png", w: 1024, h: 1024, html: renderPoloWhiteHtml(), waitReady: true },
    { name: "tex_pe_navy.png", w: 1024, h: 1024, html: renderPeNavyHtml(), waitReady: true },
    { name: "tex_pants_navy.png", w: 1024, h: 1024, html: renderPantsHtml(), waitReady: false },
    { name: "tex_eye_iris.png", w: 512, h: 512, html: renderEyeHtml(), waitReady: false },
    { name: "tex_skin_male.png", w: 1024, h: 1024, html: renderSkinHtml(false), waitReady: false },
    { name: "tex_skin_female.png", w: 1024, h: 1024, html: renderSkinHtml(true), waitReady: false },
    { name: "tex_accent_atlas.png", w: 512, h: 512, html: renderAccentAtlasHtml(), waitReady: false },
    { name: "tex_accent_white.png", w: 512, h: 512, html: renderAccentWhiteHtml(), waitReady: false },
    { name: "tex_accent_navy.png", w: 512, h: 512, html: renderAccentNavyHtml(), waitReady: false },
    { name: "tex_shoes_atlas.png", w: 512, h: 512, html: renderShoesAtlasHtml(), waitReady: false },
  ];
  try {
    for (const j of jobs) {
      const page = await browser.newPage({ viewport: { width: j.w, height: j.h }, deviceScaleFactor: 1 });
      await page.setContent(j.html, { waitUntil: "load" });
      if (j.waitReady) await page.evaluate(() => window.__ready);
      await page.waitForTimeout(80);
      const outPath = path.join(OUT_DIR, j.name);
      await page.screenshot({ path: outPath, type: "png" });
      await page.close();
      console.log(`[tex] Saved ${j.name} (${j.w}x${j.h}, ${(fs.statSync(outPath).size / 1024).toFixed(1)} KB)`);
    }
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error("[tex] ERROR:", err);
  process.exit(1);
});

