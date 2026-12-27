/**
 * Composes TWO annotated contact sheets with direct ON-IMAGE SVG callout pins (A-H)
 * and leader lines so the user can name any editable part precisely (e.g. "M1-C", "F2-G"):
 *   - previews/sheet_male_4_hairs_annotated.png   (M1-M4)
 *   - previews/sheet_female_4_hairs_annotated.png (F1-F4)
 */

import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright-core");

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PREV_DIR = path.join(__dirname, "previews");
const META_PATH = path.join(PREV_DIR, "hairs_v3_meta.json");
const CHROME_PATH = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";

const meta = JSON.parse(fs.readFileSync(META_PATH, "utf8"));

function imgUri(filename) {
  const full = path.join(PREV_DIR, filename);
  return "data:image/png;base64," + fs.readFileSync(full).toString("base64");
}

const LEGEND = [
  { code: "A", color: "#2563EB", label: "Đỉnh đầu / Volume" },
  { code: "B", color: "#7C3AED", label: "Ngôi / Chân tóc" },
  { code: "C", color: "#DB2777", label: "Tóc mái" },
  { code: "D", color: "#EA580C", label: "Tóc mai ôm má" },
  { code: "E", color: "#0891B2", label: "Phủ mang tai" },
  { code: "F", color: "#059669", label: "Tầng lọn sau đầu" },
  { code: "G", color: "#D97706", label: "Sau gáy / Đuôi / Búi & Dây" },
  { code: "H", color: "#4F46E5", label: "Độ mịn / Chất liệu & Bóng" },
];

const COLOR_MAP = Object.fromEntries(LEGEND.map((l) => [l.code, l.color]));

const VIEWS = [
  { key: "front", label: "FRONT" },
  { key: "q34", label: "3/4 VIEW" },
  { key: "side", label: "SIDE (90°)" },
  { key: "back", label: "BACK" },
  { key: "cavity", label: "HOLLOW CAVITY" },
];

/**
 * Per-view SVG overlay pin coordinates in 0..100 viewBox space:
 *   { code, tx, ty (target dot on hair), lx, ly (badge center near margin) }
 */
function getPinsForView(viewKey, slug) {
  const isSideTucked = slug === "hair_f01_side_tucked_silky";
  const isHalfUp = slug === "hair_f04_half_up_layered";
  const isTwin = slug === "hair_f02_fluffy_twintails";
  const isBuns = slug === "hair_f03_low_twin_buns";

  if (viewKey === "front") {
    return [
      { code: "A", tx: 50, ty: 19, lx: 14, ly: 19 },
      { code: "B", tx: slug.includes("m03") || isTwin || isBuns ? 50 : 41, ty: 29, lx: 86, ly: 20 },
      { code: "C", tx: 50, ty: 38, lx: 14, ly: 40 },
    ];
  }
  if (viewKey === "q34") {
    return [
      { code: "C", tx: 37, ty: 38, lx: 12, ly: 34 },
      { code: "D", tx: 60, ty: 54, lx: 86, ly: 52 },
      { code: "H", tx: 64, ty: 30, lx: 86, ly: 22 },
    ];
  }
  if (viewKey === "side") {
    const gx = isSideTucked ? 66 : isTwin ? 72 : isBuns ? 70 : isHalfUp ? 72 : 66;
    const gy = isSideTucked ? 72 : isTwin ? 44 : isBuns ? 66 : isHalfUp ? 64 : 68;
    return [
      { code: "A", tx: 48, ty: 17, lx: 15, ly: 18 },
      { code: "E", tx: 48, ty: 46, lx: 13, ly: 50 },
      { code: "G", tx: gx, ty: gy, lx: 86, ly: isTwin ? 34 : 68 },
    ];
  }
  if (viewKey === "back") {
    const gy = isTwin ? 44 : isBuns ? 62 : isSideTucked ? 72 : isHalfUp ? 68 : 68;
    const gx = isTwin ? 74 : isBuns ? 70 : 50;
    return [
      { code: "F", tx: 50, ty: 36, lx: 14, ly: 30 },
      { code: "G", tx: gx, ty: gy, lx: 86, ly: isTwin ? 36 : 72 },
    ];
  }
  return [];
}

function buildOverlaySvg(viewKey, slug) {
  const pins = getPinsForView(viewKey, slug);
  if (!pins.length) return "";
  const items = pins
    .map((p) => {
      const col = COLOR_MAP[p.code];
      return `
      <line x1="${p.tx}" y1="${p.ty}" x2="${p.lx}" y2="${p.ly}" stroke="rgba(255,255,255,0.92)" stroke-width="1.8" />
      <line x1="${p.tx}" y1="${p.ty}" x2="${p.lx}" y2="${p.ly}" stroke="${col}" stroke-width="0.95" />
      <circle cx="${p.tx}" cy="${p.ty}" r="2.2" fill="${col}" stroke="#FFFFFF" stroke-width="1.0" />
      <circle cx="${p.lx}" cy="${p.ly}" r="5.6" fill="${col}" stroke="#FFFFFF" stroke-width="1.3" />
      <text x="${p.lx}" y="${p.ly + 2.2}" text-anchor="middle" fill="#FFFFFF" font-family="Segoe UI, Arial, sans-serif" font-size="6.4" font-weight="800">${p.code}</text>`;
    })
    .join("");
  return `<svg class="overlay" viewBox="0 0 100 100" preserveAspectRatio="none">${items}</svg>`;
}

async function renderSheet(browser, gender, items, outName, title, subtitle, footerRight) {
  const isMale = gender === "male";
  const badgeBg = isMale ? "#1D5FB8" : "#B83A6F";
  const legendHtml = LEGEND.map(
    (l) => `
      <div class="leg-item">
        <span class="leg-dot" style="background:${l.color}">${l.code}</span>
        <span>${l.label}</span>
      </div>`
  ).join("");

  const rowsHtml = items
    .map((item) => {
      const cells = VIEWS.map((v) => {
        const imgFile = `${item.slug}_${v.key}.png`;
        const exists = fs.existsSync(path.join(PREV_DIR, imgFile));
        return `
        <div class="cell">
          <span class="tag">${v.label}</span>
          ${exists ? `<img src="${imgUri(imgFile)}" alt="${item.slug} ${v.label}" />` : `<div class="missing">MISSING</div>`}
          ${buildOverlaySvg(v.key, item.slug)}
        </div>`;
      }).join("");

      return `
      <div class="row">
        <div class="info">
          <div class="code-line">
            <span class="code" style="background:${badgeBg}">${item.code}</span>
            <span class="gender">${isMale ? "NAM" : "NỮ"}</span>
            <span class="ref">Ref: ${item.ref}</span>
          </div>
          <div class="name">${item.label}</div>
          <div class="slug">${item.slug}.glb</div>
          <div class="stats">
            <div><b>${item.tris.toLocaleString()}</b> tris · <b>${item.glb_kb}</b> KB GLB</div>
            <div>NM: <b>${item.rt_nonmanifold}</b> · Open: <b>${item.rt_open_edges}</b></div>
            <div>Min clear: <b>${item.min_clearance_mm} mm</b> · Clips: <b>${item.clipped_verts}</b></div>
            <div>Tex: <b>${item.rt_tex_count}</b> · UV: <b>${item.rt_has_uv ? "OK" : "NO"}</b> · AO: <b>${item.rt_has_col ? "OK" : "NO"}</b></div>
            <div>Mats: <b>${(item.rt_materials || []).join(", ")}</b></div>
          </div>
          <div class="tip">Gọi tên chỉnh sửa: <b>${item.code}-A..H</b></div>
        </div>
        <div class="grid">${cells}</div>
      </div>`;
    })
    .join("");

  const html = `<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 1920px;
    height: 1540px;
    font-family: "Segoe UI", Arial, sans-serif;
    background: #F1F5FA;
    color: #162542;
    overflow: hidden;
  }
  .sheet { display: flex; flex-direction: column; width: 100%; height: 100%; padding: 20px 26px 16px; }
  .header { display: flex; align-items: flex-end; justify-content: space-between; padding-bottom: 10px; border-bottom: 2px solid #D6E0EE; margin-bottom: 10px; }
  .kicker { font-size: 11px; font-weight: 800; letter-spacing: 0.11em; color: ${badgeBg}; text-transform: uppercase; margin-bottom: 3px; }
  .title { font-size: 25px; font-weight: 800; color: #12213D; letter-spacing: -0.015em; }
  .subtitle { font-size: 12.5px; color: #4E6080; margin-top: 2px; }
  .pills { display: flex; gap: 8px; }
  .pill { font-size: 11px; font-weight: 700; padding: 5px 12px; border-radius: 999px; background: #E6EFFC; color: #1B55A3; border: 1px solid #C5DAF7; white-space: nowrap; }
  .pill.dark { background: #162542; color: #F5F7FA; border-color: #162542; }
  .legend {
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: #FFFFFF;
    border: 1px solid #D4DFEE;
    border-radius: 10px;
    padding: 8px 14px;
    margin-bottom: 12px;
    gap: 10px;
  }
  .leg-items { display: flex; flex-wrap: wrap; gap: 14px; align-items: center; }
  .leg-item { display: flex; align-items: center; gap: 6px; font-size: 11.5px; font-weight: 600; color: #1E3154; }
  .leg-dot {
    display: inline-flex; align-items: center; justify-content: center;
    width: 19px; height: 19px; border-radius: 999px; color: #FFF;
    font-size: 10.5px; font-weight: 800;
  }
  .leg-ex { font-size: 11px; color: #4B5F82; white-space: nowrap; }
  .rows { display: flex; flex-direction: column; gap: 12px; flex: 1; }
  .row {
    display: grid;
    grid-template-columns: 274px 1fr;
    gap: 12px;
    background: #FFFFFF;
    border: 1px solid #D4DFEE;
    border-radius: 14px;
    padding: 10px 12px;
    height: 318px;
    box-shadow: 0 2px 6px rgba(18, 34, 68, 0.04);
  }
  .info { display: flex; flex-direction: column; justify-content: center; padding: 6px 10px 6px 4px; border-right: 1px solid #E5ECF5; }
  .code-line { display: flex; align-items: center; gap: 7px; margin-bottom: 7px; flex-wrap: wrap; }
  .code { color: #FFF; font-weight: 800; font-size: 13px; padding: 3px 10px; border-radius: 7px; letter-spacing: 0.04em; }
  .gender { font-size: 10.5px; font-weight: 800; color: #566887; letter-spacing: 0.08em; }
  .ref { font-size: 10px; font-weight: 600; color: #36578A; background: #EEF4FD; padding: 2px 7px; border-radius: 6px; }
  .name { font-size: 15px; font-weight: 700; color: #12213D; line-height: 1.28; margin-bottom: 3px; }
  .slug { font-size: 10.8px; font-family: Consolas, monospace; color: #2464B8; margin-bottom: 10px; }
  .stats { font-size: 11.4px; color: #4A5D7D; line-height: 1.65; }
  .stats b { color: #152544; }
  .tip {
    margin-top: 10px;
    font-size: 10.8px;
    color: #36507A;
    background: #F4F7FC;
    border: 1px dashed #B9CBE4;
    border-radius: 7px;
    padding: 5px 8px;
  }
  .grid { display: grid; grid-template-columns: repeat(5, 1fr); gap: 9px; height: 100%; }
  .cell {
    position: relative;
    background: #929AA6;
    border-radius: 10px;
    overflow: hidden;
    border: 1px solid #B7C3D4;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  .cell img { width: 100%; height: 100%; object-fit: cover; display: block; }
  .overlay { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; }
  .tag {
    position: absolute;
    top: 6px;
    left: 6px;
    z-index: 2;
    background: rgba(18, 29, 49, 0.80);
    color: #F4F7FB;
    font-size: 9.2px;
    font-weight: 700;
    letter-spacing: 0.07em;
    padding: 3px 7px;
    border-radius: 5px;
  }
  .missing { color: #FFF; font-weight: 800; font-size: 14px; }
  .footer {
    margin-top: 10px;
    padding-top: 8px;
    border-top: 1px solid #D6E0EE;
    display: flex;
    justify-content: space-between;
    font-size: 11px;
    color: #556888;
  }
</style>
</head>
<body>
  <div class="sheet">
    <div class="header">
      <div>
        <div class="kicker">USSH Virtual Sports Arena · Sculpted Anime Hair v3 (12-Vert Fluted Clumps · Calibrated to F4)</div>
        <div class="title">${title}</div>
        <div class="subtitle">${subtitle}</div>
      </div>
      <div class="pills">
        <span class="pill">0 Non-Manifold · 0 Open Edges</span>
        <span class="pill dark">1024px Velvety Charcoal-Espresso PBR</span>
      </div>
    </div>
    <div class="legend">
      <div class="leg-items">${legendHtml}</div>
      <div class="leg-ex">Ví dụ: <b>"${isMale ? "M1-C hạ mái xuống · M3-E phủ kín tai hơn" : "F2-G hạ hai chùm · F4-D ôm má hơn"}"</b></div>
    </div>
    <div class="rows">${rowsHtml}</div>
    <div class="footer">
      <span>assets-src/blender/hair_anime_v3/ · Bám trực tiếp 4-view refs trong HinhMau_Toc/</span>
      <span>${footerRight}</span>
    </div>
  </div>
</body>
</html>`;

  const outPath = path.join(PREV_DIR, outName);
  const page = await browser.newPage({ viewport: { width: 1920, height: 1540 }, deviceScaleFactor: 1 });
  await page.setContent(html, { waitUntil: "load" });
  await page.screenshot({ path: outPath });
  await page.close();
  console.log(`Wrote ${outPath} (${Math.round(fs.statSync(outPath).size / 1024)} KB)`);
}

const browser = await chromium.launch({
  executablePath: CHROME_PATH,
  headless: true,
  args: ["--no-sandbox", "--disable-gpu-sandbox"],
});

const maleItems = meta.filter((m) => m.gender === "male");
const femaleItems = meta.filter((m) => m.gender === "female");

if (maleItems.length) {
  await renderSheet(
    browser,
    "male",
    maleItems,
    "sheet_male_4_hairs_annotated.png",
    "Bộ 4 Kiểu Tóc Nam Anime v3.2 (M1–M4) — Layer L0–L4 Thống Nhất & Đỉnh Phồng Bồng Bềnh",
    "Khớp base nam gọn (1.679 m, POSE mode) · E→F liền mạch · Gốc tóc hợp nhất · M4 vuốt tơi nhẹ cân đối trán",
    "Blender 5.3 Cycles AgX · POSE mode hair_socket · Round-Trip GLB Verified"
  );
}
if (femaleItems.length) {
  await renderSheet(
    browser,
    "female",
    femaleItems,
    "sheet_female_4_hairs_annotated.png",
    "Bộ 4 Kiểu Tóc Nữ Anime v3.2 (F1–F4) — Mái Dài Cân Đối, Đuôi Mịn & F1 Vén Tai Kẹp Tóc Mới",
    "Khớp base nữ (1.633 m, POSE mode) · Không tomboy · F1 mới vén tai cách điệu + kẹp xanh navy · Giữ nguyên F4 gốc",
    "Blender 5.3 Cycles AgX · Giữ nguyên F4 golden benchmark · Round-Trip GLB Verified"
  );
}

await browser.close();
