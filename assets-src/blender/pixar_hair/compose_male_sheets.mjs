/**
 * Composes TWO high-resolution preview sheets for the 7-style Male Pixar roster:
 *   1. previews/sheet_male_pixar_new_4.png  (M1-M4 side-by-side with HinhMau_Toc/male_hair_1..4.png)
 *   2. previews/sheet_male_pixar_p1_p3.png  (Upgraded P1-P3 clean 5-view layout)
 */

import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright-core");

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PREV_DIR = path.join(__dirname, "previews");
const REF_DIR = path.resolve(__dirname, "..", "..", "..", "HinhMau_Toc");
const META_PATH = path.join(PREV_DIR, "pixar_male_meta.json");
const CHROME_PATH = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";

const meta = JSON.parse(fs.readFileSync(META_PATH, "utf8"));

function imgUri(fullPath) {
  const buf = fs.readFileSync(fullPath);
  const isJpg = buf[0] === 0xff && buf[1] === 0xd8;
  const mime = isJpg ? "image/jpeg" : "image/png";
  return `data:${mime};base64,${buf.toString("base64")}`;
}

const VIEWS = [
  { key: "front", label: "FRONT" },
  { key: "q34", label: "3/4 VIEW" },
  { key: "side", label: "SIDE (90°)" },
  { key: "back", label: "BACK" },
  { key: "cavity", label: "HOLLOW CAVITY" },
];

async function renderSheet(browser, items, outName, title, subtitle, withRef) {
  const cols = withRef ? "228px 1.28fr repeat(5, 1fr)" : "238px repeat(5, 1fr)";
  const rowsHtml = items
    .map((item) => {
      const okTopo = item.rt_nonmanifold === 0 && item.rt_open_edges === 0;
      const topoBg = okTopo ? "#DCFCE7" : "#FEE2E2";
      const topoFg = okTopo ? "#166534" : "#991B1B";

      const refPath = item.ref ? path.join(REF_DIR, item.ref) : null;
      const refCell =
        withRef && refPath && fs.existsSync(refPath)
          ? `
        <div class="cell ref-cell">
          <div class="vlabel ref-vlabel">REF · ${item.ref}</div>
          <img src="${imgUri(refPath)}" alt="${item.ref}" class="ref-img" />
        </div>`
          : "";

      const viewCells = VIEWS.map((v) => {
        const uri = imgUri(path.join(PREV_DIR, `${item.slug}_${v.key}.png`));
        return `
        <div class="cell">
          <div class="vlabel">${v.label}</div>
          <img src="${uri}" alt="${item.code} ${v.label}" />
        </div>`;
      }).join("\n");

      return `
      <div class="row" style="grid-template-columns:${cols}">
        <div class="info">
          <div class="badge-line">
            <span class="code">${item.code}</span>
            <span class="pill" style="background:#DBEAFE;color:#1E40AF">${item.group === "promoted" ? "NAM · P1-P3" : "NAM · MỚI"}</span>
          </div>
          <div class="title">${item.label}</div>
          <div class="slug">${item.slug}.glb</div>
          <div class="metrics">
            <div><span class="pill" style="background:${topoBg};color:${topoFg}">NM: ${item.rt_nonmanifold} · Open: ${item.rt_open_edges}</span></div>
            <div><b>${item.rt_tris.toLocaleString("en-US")}</b> tris · <b>${item.glb_kb} KB</b></div>
            <div>Min clear: <b>${item.min_clearance_mm} mm</b> · Clips: <b>${item.clipped_verts}</b></div>
            <div>UV: <b>${item.rt_has_uv ? "OK" : "NO"}</b> · Col AO: <b>${item.rt_has_col ? "OK" : "NO"}</b> · Tex: <b>${item.rt_tex_count}</b></div>
            <div>Mats: <b>${item.rt_materials.join(", ")}</b></div>
            ${item.ref ? `<div class="ref-note">Ref: ${item.ref}</div>` : `<div class="ref-note">Upgraded from 28_male_*</div>`}
          </div>
        </div>
        ${refCell}
        ${viewCells}
      </div>`;
    })
    .join("\n");

  const html = `<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1960px;
    background: #F1F5F9;
    font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
    color: #0F172A;
    padding: 20px 24px 26px;
  }
  .header {
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    margin-bottom: 14px;
    padding-bottom: 12px;
    border-bottom: 2px solid #CBD5E1;
  }
  .header h1 { font-size: 22px; font-weight: 800; letter-spacing: -0.02em; }
  .header p { font-size: 13px; color: #475569; margin-top: 3px; }
  .header-tags { display: flex; gap: 8px; flex-wrap: wrap; }
  .htag {
    background: #0F172A;
    color: #F8FAFC;
    font-size: 11px;
    font-weight: 600;
    padding: 5px 10px;
    border-radius: 999px;
  }
  .htag.accent { background: #2563EB; }
  .htag.ok { background: #059669; }
  .row {
    display: grid;
    gap: 8px;
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 14px;
    padding: 10px;
    margin-bottom: 12px;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.05);
  }
  .info {
    display: flex;
    flex-direction: column;
    gap: 5px;
    padding: 4px 6px;
    font-size: 11.5px;
    line-height: 1.4;
  }
  .badge-line { display: flex; align-items: center; gap: 6px; }
  .code {
    background: #0F172A;
    color: #FFFFFF;
    font-weight: 800;
    font-size: 12px;
    padding: 3px 9px;
    border-radius: 6px;
  }
  .pill {
    font-size: 10.5px;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 999px;
    display: inline-block;
  }
  .title { font-size: 14.5px; font-weight: 800; color: #0F172A; margin-top: 2px; }
  .slug { font-size: 10.5px; color: #64748B; font-family: Consolas, monospace; word-break: break-all; }
  .metrics {
    margin-top: 4px;
    padding-top: 6px;
    border-top: 1px solid #E2E8F0;
    display: flex;
    flex-direction: column;
    gap: 3px;
    color: #334155;
    font-size: 11px;
  }
  .ref-note { margin-top: 4px; font-size: 10px; color: #64748B; font-style: italic; }
  .cell {
    position: relative;
    border-radius: 10px;
    overflow: hidden;
    background: #94A3B8;
    border: 1px solid #CBD5E1;
    height: ${withRef ? "265px" : "305px"};
  }
  .ref-cell { background: #E5E7EB; border: 2px solid #2563EB; }
  .cell img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
  }
  .cell img.ref-img { object-fit: contain; }
  .vlabel {
    position: absolute;
    top: 6px;
    left: 6px;
    background: rgba(15, 23, 42, 0.78);
    color: #F8FAFC;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.04em;
    padding: 2px 7px;
    border-radius: 5px;
    z-index: 2;
  }
  .ref-vlabel { background: rgba(37, 99, 235, 0.90); }
  .footer {
    display: flex;
    justify-content: space-between;
    font-size: 11px;
    color: #64748B;
    margin-top: 4px;
  }
</style>
</head>
<body>
  <div class="header">
    <div>
      <h1>${title}</h1>
      <p>${subtitle}</p>
    </div>
    <div class="header-tags">
      <span class="htag accent">Method A · HD Multi-Strand v5.0</span>
      <span class="htag ok">24-Vert 5-Ridge + Splits · 2048px</span>
      <span class="htag">Production GLB Verified</span>
    </div>
  </div>
  ${rowsHtml}
  <div class="footer">
    <span>Production: apps/web/public/assets/models/hairs/ · assets-src/blender/scenes/hairs/ · assets-src/blender/pixar_hair/</span>
    <span>Blender 5.3.1 Cycles AgX · Method A HD Multi-Strand v5.0 · POSE Mode hair_socket · 2048px Fiber PBR</span>
  </div>
</body>
</html>`;

  const outPng = path.join(PREV_DIR, outName);
  const page = await browser.newPage({ viewport: { width: 1960, height: 1080 }, deviceScaleFactor: 1 });
  await page.setContent(html, { waitUntil: "load" });
  await page.waitForTimeout(200);
  await page.screenshot({ path: outPng, fullPage: true });
  await page.close();
  console.log(`[SHEET] Saved ${outPng}`);
}

const browser = await chromium.launch({
  executablePath: CHROME_PATH,
  headless: true,
  args: ["--no-sandbox", "--disable-gpu-sandbox"],
});

const newItems = meta.filter((m) => m.group === "new");
const promItems = meta.filter((m) => m.group === "promoted");

if (newItems.length) {
  await renderSheet(
    browser,
    newItems,
    "sheet_male_pixar_new_4.png",
    "Bộ 4 Kiểu Tóc Nam HD Multi-Strand v5.0 (M1–M4) — Từ HinhMau_Toc/male_hair_1..4.png",
    "Method A (24-vert 5-ridge + split sub-strands + wispy flyaways) · Ôm sát viền tai (az 73–81°) · Mái dài kín hõm đầu · Trải sóng liền mạch đỉnh → gáy",
    true
  );
}
if (promItems.length) {
  await renderSheet(
    browser,
    promItems,
    "sheet_male_pixar_p1_p3.png",
    "Bộ 3 Kiểu Tóc Nam HD Multi-Strand v5.0 Đã Duyệt (P1–P3)",
    "Method A (24-vert 5-ridge + splits + 2048px PBR) · Bịt kín lưng đầu bằng sóng dài đỉnh → gáy · Tóc mai ôm sát viền tai · Mái dài kín cap",
    false
  );
}

await browser.close();
