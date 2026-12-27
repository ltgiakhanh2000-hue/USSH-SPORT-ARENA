/**
 * Composes annotated contact sheet previews/sheet_anime_4_hairs.png
 * using playwright-core + local Chrome (matches character_pipeline/compose_v3_hair_sheets.mjs).
 */

import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright-core");

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PREV_DIR = path.join(__dirname, "previews");
const META_PATH = path.join(PREV_DIR, "anime_hairs_meta.json");
const CHROME_PATH = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";

const meta = JSON.parse(fs.readFileSync(META_PATH, "utf8"));

function imgUri(filename) {
  const full = path.join(PREV_DIR, filename);
  return "data:image/png;base64," + fs.readFileSync(full).toString("base64");
}

const VIEWS = [
  { key: "front", label: "FRONT" },
  { key: "q34", label: "3/4 VIEW" },
  { key: "side", label: "SIDE (90°)" },
  { key: "back", label: "BACK" },
  { key: "cavity", label: "HOLLOW CAVITY" },
];

const rowsHtml = meta
  .map((item) => {
    const isMale = item.gender === "male";
    const badgeColor = isMale ? "#1D5FB8" : "#B83A6F";
    const cells = VIEWS.map(
      (v) => `
      <div class="cell">
        <span class="tag">${v.label}</span>
        <img src="${imgUri(`${item.slug}_${v.key}.png`)}" alt="${item.slug} ${v.label}" />
      </div>`
    ).join("");

    return `
    <div class="row">
      <div class="info">
        <div class="code-line">
          <span class="code" style="background:${badgeColor}">${item.code}</span>
          <span class="gender">${isMale ? "NAM" : "NỮ"}</span>
        </div>
        <div class="name">${item.label}</div>
        <div class="slug">${item.slug}.glb</div>
        <div class="stats">
          <div><b>${item.tris.toLocaleString()}</b> tris</div>
          <div><b>${item.glb_kb}</b> KB GLB</div>
          <div>NM: <b>${item.nonmanifold}</b> · Open: <b>${item.open_edges}</b></div>
          <div>Min clearance: <b>${item.min_clearance_mm} mm</b></div>
          <div>Textures: <b>${item.rt_tex_count}</b> · UV: <b>${item.rt_has_uv ? "OK" : "NO"}</b> · AO: <b>${item.rt_has_col ? "OK" : "NO"}</b></div>
        </div>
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
    height: 1460px;
    font-family: "Segoe UI", Arial, sans-serif;
    background: #F4F7FB;
    color: #1A2B4C;
    overflow: hidden;
  }
  .sheet { display: flex; flex-direction: column; width: 100%; height: 100%; padding: 24px 28px 18px; }
  .header { display: flex; align-items: flex-end; justify-content: space-between; padding-bottom: 12px; border-bottom: 2px solid #DCE4F0; margin-bottom: 16px; }
  .kicker { font-size: 11px; font-weight: 800; letter-spacing: 0.11em; color: #2B74C7; text-transform: uppercase; margin-bottom: 4px; }
  .title { font-size: 26px; font-weight: 800; color: #152544; letter-spacing: -0.015em; }
  .subtitle { font-size: 12.5px; color: #526485; margin-top: 3px; }
  .pills { display: flex; gap: 8px; }
  .pill { font-size: 11px; font-weight: 700; padding: 6px 12px; border-radius: 999px; background: #E7F0FC; color: #1E5AA8; border: 1px solid #C8DCF6; white-space: nowrap; }
  .pill.dark { background: #1A2B4C; color: #F5F7FA; border-color: #1A2B4C; }
  .rows { display: flex; flex-direction: column; gap: 14px; flex: 1; }
  .row {
    display: grid;
    grid-template-columns: 265px 1fr;
    gap: 14px;
    background: #FFFFFF;
    border: 1px solid #D7E0EE;
    border-radius: 14px;
    padding: 12px;
    height: 306px;
    box-shadow: 0 2px 6px rgba(20, 40, 80, 0.04);
  }
  .info { display: flex; flex-direction: column; justify-content: center; padding: 8px 10px; border-right: 1px solid #E5ECF5; }
  .code-line { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
  .code { color: #FFF; font-weight: 800; font-size: 13px; padding: 3px 10px; border-radius: 7px; letter-spacing: 0.04em; }
  .gender { font-size: 11px; font-weight: 800; color: #5A6B89; letter-spacing: 0.08em; }
  .name { font-size: 14.5px; font-weight: 700; color: #152544; line-height: 1.32; margin-bottom: 4px; }
  .slug { font-size: 11px; font-family: Consolas, monospace; color: #2B74C7; margin-bottom: 12px; }
  .stats { font-size: 11.5px; color: #4A5B7A; line-height: 1.65; }
  .stats b { color: #1A2B4C; }
  .grid { display: grid; grid-template-columns: repeat(5, 1fr); gap: 10px; height: 100%; }
  .cell {
    position: relative;
    background: #7A8596;
    border-radius: 10px;
    overflow: hidden;
    border: 1px solid #BAC6D6;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  .cell img { width: 100%; height: 100%; object-fit: cover; display: block; }
  .tag {
    position: absolute;
    top: 7px;
    left: 7px;
    background: rgba(20, 32, 54, 0.78);
    color: #F4F7FB;
    font-size: 9.5px;
    font-weight: 700;
    letter-spacing: 0.07em;
    padding: 3px 7px;
    border-radius: 5px;
  }
  .footer {
    margin-top: 12px;
    padding-top: 10px;
    border-top: 1px solid #DCE4F0;
    display: flex;
    justify-content: space-between;
    font-size: 11.5px;
    color: #5C6F90;
  }
</style>
</head>
<body>
  <div class="sheet">
    <div class="header">
      <div>
        <div class="kicker">USSH Virtual Sports Arena · Modular Anime Ribbon Hair v3 (Reference-Inspired)</div>
        <div class="title">Bộ 4 Mẫu Tóc Anime Mới (2 Nam + 2 Nữ) — Khớp Mặt Nam Gọn &amp; Round-Trip GLB</div>
        <div class="subtitle">Silky Flat-Curved Ribbons (5:1–6:1) · Không răng cưa / không chổi lau sàn · Gắn trực tiếp qua hair_socket (POSE mode)</div>
      </div>
      <div class="pills">
        <span class="pill">0 Non-Manifold · 0 Open Edges</span>
        <span class="pill dark">Charcoal-Plum Silky Strand PBR</span>
      </div>
    </div>
    <div class="rows">${rowsHtml}</div>
    <div class="footer">
      <span>assets-src/blender/hair_anime_v2/ · M1/M2 bám ảnh tham khảo nam 2 · F1/F2 bám ảnh tham khảo nữ 3</span>
      <span>Blender 5.3 Cycles AgX · 1024px Silky Combed-Strand Albedo / Normal / Roughness + Col AO</span>
    </div>
  </div>
</body>
</html>`;

const htmlPath = path.join(PREV_DIR, "_sheet.html");
const outPath = path.join(PREV_DIR, "sheet_anime_4_hairs.png");
fs.writeFileSync(htmlPath, html, "utf8");

const browser = await chromium.launch({
  executablePath: CHROME_PATH,
  headless: true,
  args: ["--no-sandbox", "--disable-gpu-sandbox"],
});
const page = await browser.newPage({ viewport: { width: 1920, height: 1460 }, deviceScaleFactor: 1 });
await page.setContent(html, { waitUntil: "load" });
await page.screenshot({ path: outPath });
await browser.close();
fs.unlinkSync(htmlPath);
console.log(`Wrote ${outPath} (${Math.round(fs.statSync(outPath).size / 1024)} KB)`);
