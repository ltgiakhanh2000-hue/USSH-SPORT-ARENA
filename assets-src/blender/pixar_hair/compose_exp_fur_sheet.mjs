/**
 * Composes TWO high-resolution side-by-side comparison sheets (3 rows x 5 views):
 *   1. previews/exp_fur_highres/sheet_exp_male_m4.png   (Male M4: Baseline vs HD Mesh vs Fur Curves)
 *   2. previews/exp_fur_highres/sheet_exp_female_f4.png (Female F4: Baseline vs HD Mesh vs Fur Curves)
 */

import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright-core");

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PREV_DIR = path.join(__dirname, "previews");
const EXP_DIR = path.join(PREV_DIR, "exp_fur_highres");
const META_PATH = path.join(EXP_DIR, "exp_meta.json");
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
  { key: "closeup", label: "MACRO CLOSE-UP" },
];

function findProdGlbKb(slug) {
  const p = path.resolve(__dirname, "..", "..", "..", "apps", "web", "public", "assets", "models", "hairs", `${slug}.glb`);
  if (!fs.existsSync(p)) return "—";
  return (fs.statSync(p).size / 1024).toFixed(1);
}

function buildRows(prefix, genderLabel, prodSlug) {
  const b = meta[`${prefix}_base`];
  const h = meta[`${prefix}_hd`];
  const f = meta[`${prefix}_fur`];
  const baseKb = findProdGlbKb(prodSlug);

  return [
    {
      badge: "BASELINE",
      badgeBg: "#E2E8F0",
      badgeFg: "#0F172A",
      code: `${b.code} · GỐC`,
      title: "Pixar Sculpted v4 (Hiện tại)",
      sub: `${prodSlug}.glb`,
      metricsHtml: `
        <div><span class="pill" style="background:#DCFCE7;color:#166534">Production Game-Ready GLB</span></div>
        <div><b>${b.tris.toLocaleString("en-US")}</b> tris · <b>${b.verts.toLocaleString("en-US")}</b> verts · <b>${baseKb} KB</b></div>
        <div>Mặt cắt: <b>12-vert fluted</b> · Texture: <b>1024px</b></div>
        <div>NM: <b>${b.nonmanifold}</b> · Open: <b>${b.open_edges}</b></div>
        <div>Mats: <b>${(b.materials || []).join(", ")}</b></div>
        <div class="note">Rất nhẹ cho sảnh 100 người chơi, ít chia sớ nhỏ ở cận cảnh.</div>
      `,
      getImg: (vk) =>
        vk === "closeup"
          ? path.join(EXP_DIR, `${prefix}_base_closeup.png`)
          : path.join(PREV_DIR, `${prodSlug}_${vk}.png`),
    },
    {
      badge: "METHOD A · HD MESH",
      badgeBg: "#DBEAFE",
      badgeFg: "#1E40AF",
      code: `${h.code} · HD`,
      title: "High-Density Multi-Strand Mesh",
      sub: `${prefix}_hd.glb (Isolated R&D)`,
      metricsHtml: `
        <div><span class="pill" style="background:#DBEAFE;color:#1E40AF">Game-Ready GLB / Three.js</span></div>
        <div><b>${h.rt_tris.toLocaleString("en-US")}</b> tris · <b>${h.verts.toLocaleString("en-US")}</b> verts · <b>${h.glb_kb} KB</b></div>
        <div>Mặt cắt: <b>24-vert (5 sống/4 rãnh)</b> · Tex: <b>2048px</b></div>
        <div>Split strands: <b>+${h.split_strands}</b> · Wisps: <b>+${h.flyaway_wisps}</b></div>
        <div>NM: <b>${h.rt_nonmanifold}</b> · Open: <b>${h.rt_open_edges}</b> · Min clear: <b>${h.min_clearance_mm} mm</b></div>
        <div>Mats: <b>${(h.rt_materials || []).join(", ")}</b></div>
        <div class="note">Tăng ~${(h.rt_tris / b.tris).toFixed(1)}× poly, giữ nguyên xuất trực tiếp Three.js/GLB.</div>
      `,
      getImg: (vk) => path.join(EXP_DIR, `${prefix}_hd_${vk}.png`),
    },
    {
      badge: "METHOD B · FUR HAIR",
      badgeBg: "#FCE7F3",
      badgeFg: "#9D174D",
      code: `${f.code} · FUR`,
      title: "Blender 5.3 Fur Hair (CURVES)",
      sub: `${prefix}_fur.blend (Isolated R&D)`,
      metricsHtml: `
        <div><span class="pill" style="background:#FEF3C7;color:#92400E">Cycles Fur Groom (Pre-render / Bake)</span></div>
        <div><b>${f.curves.toLocaleString("en-US")}</b> sợi · <b>${f.total_points.toLocaleString("en-US")}</b> điểm điều khiển</div>
        <div>Under-fur: <b>${f.under_fur_curves.toLocaleString("en-US")}</b> · Bundle: <b>${f.bundle_curves.toLocaleString("en-US")}</b> · Fly: <b>${f.flyaway_curves.toLocaleString("en-US")}</b></div>
        <div>Shader: <b>Principled Hair BSDF</b> (CHIANG/MELANIN)</div>
        <div>Render: <b>Cycles STRIP</b> (${f.points_per_curve} pts/sợi)</div>
        <div class="note">Không xuất thẳng thành mesh nhẹ sang Three.js; dùng để render/bake card/shell.</div>
      `,
      getImg: (vk) => path.join(EXP_DIR, `${prefix}_fur_${vk}.png`),
    },
  ];
}

async function renderSheet(browser, prefix, title, subtitle, prodSlug, outName) {
  const rows = buildRows(prefix, prefix === "m4" ? "NAM" : "NỮ", prodSlug);
  const rowsHtml = rows
    .map((r) => {
      const cells = VIEWS.map((v) => {
        const uri = imgUri(r.getImg(v.key));
        const isMacro = v.key === "closeup";
        return `
        <div class="cell ${isMacro ? "macro" : ""}">
          <div class="vlabel ${isMacro ? "macro-label" : ""}">${v.label}</div>
          <img src="${uri}" alt="${r.code} ${v.label}" />
        </div>`;
      }).join("\n");

      return `
      <div class="row">
        <div class="info">
          <div class="badge-line">
            <span class="code">${r.code}</span>
            <span class="pill" style="background:${r.badgeBg};color:${r.badgeFg}">${r.badge}</span>
          </div>
          <div class="title">${r.title}</div>
          <div class="slug">${r.sub}</div>
          <div class="metrics">${r.metricsHtml}</div>
        </div>
        ${cells}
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
  .htag.blue { background: #2563EB; }
  .htag.pink { background: #BE185D; }
  .row {
    display: grid;
    grid-template-columns: 280px repeat(5, 1fr);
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
    line-height: 1.42;
  }
  .badge-line { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
  .code {
    background: #0F172A;
    color: #FFFFFF;
    font-weight: 800;
    font-size: 12px;
    padding: 3px 9px;
    border-radius: 6px;
  }
  .pill {
    font-size: 10px;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 999px;
    display: inline-block;
  }
  .title { font-size: 15px; font-weight: 800; color: #0F172A; margin-top: 3px; }
  .slug { font-size: 10.5px; color: #64748B; font-family: Consolas, monospace; word-break: break-all; }
  .metrics {
    margin-top: 5px;
    padding-top: 7px;
    border-top: 1px solid #E2E8F0;
    display: flex;
    flex-direction: column;
    gap: 4px;
    color: #334155;
    font-size: 11px;
  }
  .note {
    margin-top: 4px;
    padding: 5px 7px;
    background: #F8FAFC;
    border-left: 3px solid #94A3B8;
    border-radius: 4px;
    font-size: 10.5px;
    color: #475569;
  }
  .cell {
    position: relative;
    border-radius: 10px;
    overflow: hidden;
    background: #94A3B8;
    border: 1px solid #CBD5E1;
    height: 315px;
  }
  .cell.macro { border: 2px solid #2563EB; }
  .cell img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
  }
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
  .macro-label { background: rgba(37, 99, 235, 0.92); }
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
      <span class="htag">Baseline v4</span>
      <span class="htag blue">Method A · HD Mesh (GLB)</span>
      <span class="htag pink">Method B · Fur Hair (CURVES)</span>
    </div>
  </div>
  ${rowsHtml}
  <div class="footer">
    <span>Isolated R&D: assets-src/blender/pixar_hair/previews/exp_fur_highres/ (không sửa file production)</span>
    <span>Blender 5.3.1 Cycles AgX · Studio 5-Point Lighting · POSE Mode hair_socket</span>
  </div>
</body>
</html>`;

  const outPng = path.join(EXP_DIR, outName);
  const page = await browser.newPage({ viewport: { width: 1960, height: 1140 }, deviceScaleFactor: 1 });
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

if (meta.m4_base && meta.m4_hd && meta.m4_fur) {
  await renderSheet(
    browser,
    "m4",
    "Thử Nghiệm Tóc Nam (M4 · 6/4 Middle-Part Comma) — Gốc vs Tăng Điểm Mesh vs Fur Hair",
    "So sánh trực tiếp chất lượng chi tiết sợi tóc ở 5 góc (gồm Macro Close-up 105mm) · Cùng luồng chải & ánh sáng studio",
    "hair_m04_middle_part_comma",
    "sheet_exp_male_m4.png"
  );
}

if (meta.f4_base && meta.f4_hd && meta.f4_fur) {
  await renderSheet(
    browser,
    "f4",
    "Thử Nghiệm Tóc Nữ (F4 · Half-Up Layered Waves) — Gốc vs Tăng Điểm Mesh vs Fur Hair",
    "So sánh trực tiếp chất lượng chi tiết sợi tóc ở 5 góc (gồm Macro Close-up 105mm) · Bảo toàn kẹp/dây buộc xanh cobalt-navy",
    "hair_f04_half_up_layered",
    "sheet_exp_female_f4.png"
  );
}

await browser.close();
