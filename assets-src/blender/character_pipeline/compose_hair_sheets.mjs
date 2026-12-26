/**
 * Composes 4 high-resolution annotated preview sheets for the 2 smooth hairless
 * student bases + 9 modular black FAH-reference hairstyles (with hollow hat cavities).
 *
 * Outputs into assets-src/blender/previews/hairs/:
 *   - sheet_hairless_bases.png        (1920x1120)
 *   - sheet_hairs_01_to_05.png        (2160x1620)
 *   - sheet_hairs_06_to_09.png        (2160x1340)
 *   - sheet_hairs_fitted_showcase.png (1920x1420)
 */

import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright-core");

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PREV_DIR = path.resolve(__dirname, "..", "previews", "hairs");
const RAW_DIR = path.join(PREV_DIR, "raw");
const CHROME_PATH = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";

const fit = JSON.parse(fs.readFileSync(path.join(__dirname, "cranium_fit.json"), "utf8"));
const meta = JSON.parse(fs.readFileSync(path.join(RAW_DIR, "hairs_meta.json"), "utf8"));

function imgUri(name) {
  return "data:image/png;base64," + fs.readFileSync(path.join(RAW_DIR, name)).toString("base64");
}

const BASE_CSS = `
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    font-family: "Segoe UI", Arial, sans-serif;
    background: #F4F7FB;
    color: #1A2B4C;
    overflow: hidden;
  }
  .sheet { display: flex; flex-direction: column; width: 100%; height: 100%; padding: 24px 28px 18px; }
  .header { display: flex; align-items: flex-end; justify-content: space-between; padding-bottom: 12px; border-bottom: 2px solid #DCE4F0; margin-bottom: 14px; }
  .kicker { font-size: 11px; font-weight: 800; letter-spacing: 0.10em; color: #2B74C7; text-transform: uppercase; margin-bottom: 3px; }
  .title { font-size: 25px; font-weight: 800; color: #152544; letter-spacing: -0.015em; }
  .subtitle { font-size: 12px; color: #526485; margin-top: 2px; }
  .pills { display: flex; gap: 8px; }
  .pill { font-size: 11px; font-weight: 700; padding: 5px 12px; border-radius: 999px; background: #E7F0FC; color: #1E5AA8; border: 1px solid #C8DCF6; white-space: nowrap; }
  .pill.dark { background: #1A2B4C; color: #F5F7FA; border-color: #1A2B4C; }
  .footer { margin-top: auto; padding-top: 10px; border-top: 1px solid #DCE4F0; display: flex; justify-content: space-between; align-items: center; font-size: 11px; color: #5C6F90; }
  .cell { position: relative; background: #DCE2EA; border-radius: 10px; border: 1px solid #CAD4E2; overflow: hidden; }
  .cell img { width: 100%; height: 100%; object-fit: cover; display: block; }
  .tag {
    position: absolute; top: 7px; left: 50%; transform: translateX(-50%);
    background: rgba(21,37,68,0.85); color: #fff; font-size: 9.5px; font-weight: 800;
    letter-spacing: 0.05em; padding: 2px 9px; border-radius: 999px; white-space: nowrap;
  }
  .tag.cav { background: rgba(19, 123, 140, 0.92); }
`;

function sheetHairlessHtml() {
  const m = fit.male;
  const f = fit.female;
  const angles = [
    ["front", "FRONT (−Y)"],
    ["three_quarter", "3/4 FRONT"],
    ["side", "SIDE (90°)"],
    ["back", "BACK (+Y)"],
    ["top", "TOP-DOWN (+Z)"],
  ];
  const row = (gender, label, info, badgeColor) => `
    <div style="background:#fff;border:1px solid #D5DFEC;border-radius:14px;padding:12px 14px;margin-bottom:14px;">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
        <div style="display:flex;align-items:center;gap:10px;">
          <span style="background:${badgeColor};color:#fff;font-size:11px;font-weight:800;padding:4px 12px;border-radius:999px;">${label}</span>
          <span style="font-size:12px;font-weight:700;color:#1A2B4C;">char_student_${gender}_hairless (.blend / .glb)</span>
        </div>
        <div style="font-size:11px;color:#475D82;">
          Ellipsoid: <b>R=(${info.radii.map((v) => v.toFixed(3)).join(", ")}) m</b> •
          Socket: <b>(${info.center.map((v) => v.toFixed(3)).join(", ")})</b> •
          Scale: <b>(${info.socket_scale.map((v) => v.toFixed(3)).join(", ")})</b> •
          <b>${info.tris.toLocaleString("en-US")} tris</b> • <b>${info.glb_mb.toFixed(3)} MB</b> •
          Open scalp edges: <b style="color:#15803D;">${info.open_scalp_edges}</b>
        </div>
      </div>
      <div style="display:grid;grid-template-columns:repeat(5,1fr);gap:12px;">
        ${angles.map(([k, t]) => `<div class="cell" style="height:320px;"><img src="${imgUri(`hairless_${gender}_${k}.png`)}" /><div class="tag">${t}</div></div>`).join("")}
      </div>
    </div>`;

  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>${BASE_CSS}
    html,body{width:1920px;height:1120px;}
  </style></head><body><div class="sheet">
    <div class="header">
      <div>
        <div class="kicker">USSH Virtual Sports Arena — Modular Character Base Sheet 01 / 04</div>
        <div class="title">2 Nhân Vật Gốc Không Tóc — Khối Sọ Tròn Mịn (Từ _v1.blend, Giữ Nguyên File Gốc)</div>
        <div class="subtitle">Giữ nguyên toàn bộ mặt, shape key (Basis / blink / smile / young_face), pose_relaxed &amp; rig arm_student • Đã gắn node hair_socket chuẩn trên xương head</div>
      </div>
      <div class="pills">
        <span class="pill">FILE GỐC _v1.blend: KHÔNG ĐỤNG</span>
        <span class="pill dark">0 OPEN SCALP EDGES</span>
      </div>
    </div>
    ${row("male", "♂ NAM (CANONICAL 1.0×)", m, "#1A2B4C")}
    ${row("female", "♀ NỮ (AUTO-SCALED SOCKET)", f, "#137B8C")}
    <div style="background:#1A2B4C;color:#fff;border-radius:10px;padding:10px 16px;font-size:11.5px;display:flex;justify-content:space-between;align-items:center;">
      <span><b>Cơ chế gắn tóc modular trong game (Three.js / R3F):</b> Load <code>hairs/hair_0X_*.glb</code> rồi attach làm con trực tiếp của node <code>hair_socket</code> (tự căn chỉnh kích thước &amp; xoay theo xương <code>head</code>).</span>
      <span style="color:#7CD4F0;font-weight:700;">Y-up • Z=0 • Ready for Customization</span>
    </div>
    <div class="footer">
      <div>char_student_male_hairless.blend/.glb • char_student_female_hairless.blend/.glb</div>
      <div style="font-weight:700;color:#2B74C7;">Smooth Reconstructed Cranium + Standardized hair_socket</div>
    </div>
  </div></body></html>`;
}

function sheetHairCatalogHtml(items, numLabel, title, sub, hPx) {
  const cols = [
    ["front", "FRONT", ""],
    ["right", "RIGHT SIDE", ""],
    ["back", "BACK", ""],
    ["left", "LEFT SIDE", ""],
    ["cavity", "HOLLOW CAVITY (HÕM)", "cav"],
  ];

  const rows = items.map((it) => `
    <div style="background:#fff;border:1px solid #D5DFEC;border-radius:12px;padding:10px 12px;display:grid;grid-template-columns:255px 1fr;gap:14px;align-items:center;">
      <div style="display:flex;flex-direction:column;gap:6px;padding:4px 6px;">
        <div style="display:flex;align-items:center;gap:8px;">
          <span style="background:#1A2B4C;color:#fff;font-size:12px;font-weight:800;padding:3px 10px;border-radius:6px;">${it.code}</span>
          <span style="font-size:11px;font-weight:800;color:${it.target === "male" ? "#2B74C7" : "#137B8C"};text-transform:uppercase;">${it.target === "male" ? "♂ Nam" : "♀ Nữ"}</span>
        </div>
        <div style="font-size:14px;font-weight:800;color:#152544;line-height:1.25;">${it.label}</div>
        <div style="font-size:10.5px;color:#526485;word-break:break-all;"><code>${it.slug}.glb</code></div>
        <div style="margin-top:4px;font-size:11px;color:#3F5376;line-height:1.55;">
          • Triangles: <b>${it.tris.toLocaleString("en-US")}</b><br/>
          • Dung lượng: <b>${it.glb_kb.toFixed(1)} KB</b><br/>
          • Màu mặc định: <b>Đen (#161418)</b><br/>
          • Materials: <b>${it.materials.join(", ")}</b>
        </div>
      </div>
      <div style="display:grid;grid-template-columns:repeat(5,1fr);gap:10px;">
        ${cols.map(([k, lbl, cls]) => `<div class="cell" style="height:248px;"><img src="${imgUri(`${it.slug}_${k}.png`)}" /><div class="tag ${cls}">${lbl}</div></div>`).join("")}
      </div>
    </div>`).join("");

  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>${BASE_CSS}
    html,body{width:2160px;height:${hPx}px;}
  </style></head><body><div class="sheet">
    <div class="header">
      <div>
        <div class="kicker">Modular Black Hair Catalog — Sheet ${numLabel} / 04 (FAH Reference Sculpted Shells)</div>
        <div class="title">${title}</div>
        <div class="subtitle">${sub}</div>
      </div>
      <div class="pills">
        <span class="pill">ORIGIN = CRANIUM CENTER (0,0,0)</span>
        <span class="pill dark">DOUBLE-WALLED HOLLOW CAP</span>
      </div>
    </div>
    <div style="display:flex;flex-direction:column;gap:12px;flex:1;">${rows}</div>
    <div class="footer">
      <div>Tất cả mẫu tóc mặc định màu đen dịu (#161418, Roughness 0.58) • Hõm nón trong trơn mịn đúng bán kính sọ</div>
      <div style="font-weight:700;color:#2B74C7;">Exported glTF Y-up → apps/web/public/assets/models/hairs/</div>
    </div>
  </div></body></html>`;
}

function sheetFittedShowcaseHtml() {
  const cards = meta.map((it) => `
    <div style="background:#fff;border:1px solid #D5DFEC;border-radius:12px;padding:10px;display:flex;flex-direction:column;gap:8px;">
      <div class="cell" style="height:368px;background:#B7C4D6;"><img src="${imgUri(`${it.slug}_fitted.png`)}" style="object-fit:contain;" />
        <div class="tag" style="background:${it.target === "male" ? "rgba(26,43,76,0.92)" : "rgba(19,123,140,0.92)"};">${it.code} • ${it.slug}</div>
      </div>
      <div style="display:flex;justify-content:space-between;align-items:center;padding:0 4px;">
        <div style="font-size:12.5px;font-weight:800;color:#152544;">${it.label}</div>
        <div style="font-size:10.5px;color:#526485;"><b>${it.tris.toLocaleString("en-US")}</b> tris • <b>${it.glb_kb.toFixed(1)} KB</b></div>
      </div>
    </div>`).join("");

  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>${BASE_CSS}
    html,body{width:1920px;height:1520px;}
  </style></head><body><div class="sheet">
    <div class="header">
      <div>
        <div class="kicker">Fitted Verification Showcase — Sheet 04 / 04</div>
        <div class="title">Kiểm Chứng Lắp Ráp 9 Kiểu Tóc Đen Modular Lên 2 Nhân Vật Gốc Không Tóc</div>
        <div class="subtitle">Gắn trực tiếp vào node <code>hair_socket</code> trên xương <code>head</code> — không xuyên sọ, ôm sát trán &amp; sau gáy như nón đội đầu</div>
      </div>
      <div class="pills">
        <span class="pill">H1–H5: GẮN TRÊN NAM</span>
        <span class="pill dark">H6–H9: GẮN TRÊN NỮ</span>
      </div>
    </div>
    <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:14px;flex:1;">${cards}</div>
    <div class="footer">
      <div>Mỗi kiểu tóc là 1 file .blend &amp; .glb độc lập — dùng chung cho cả Nam và Nữ nhờ scale tự động của hair_socket</div>
      <div style="font-weight:700;color:#2B74C7;">Images 9 &amp; 10 uploaded were identical duplicates → 9 unique hairstyles built</div>
    </div>
  </div></body></html>`;
}

async function main() {
  const browser = await chromium.launch({
    executablePath: CHROME_PATH,
    headless: true,
    args: ["--no-sandbox", "--disable-gpu"],
  });
  const jobs = [
    { name: "sheet_hairless_bases.png", w: 1920, h: 1120, html: sheetHairlessHtml() },
    {
      name: "sheet_hairs_01_to_05.png", w: 2160, h: 1620,
      html: sheetHairCatalogHtml(
        meta.slice(0, 5), "02",
        "Danh Mục 5 Kiểu Tóc Ngắn / Nam (H1 – H5)",
        "Đối chiếu 4 góc nhìn (Front, Right, Back, Left) + góc dưới lộ hõm nón rỗng bên trong",
        1620
      ),
    },
    {
      name: "sheet_hairs_06_to_09.png", w: 2160, h: 1340,
      html: sheetHairCatalogHtml(
        meta.slice(5, 9), "03",
        "Danh Mục 4 Kiểu Tóc Buộc / Búi / Dài (H6 – H9)",
        "Đối chiếu 4 góc nhìn (Front, Right, Back, Left) + góc dưới lộ hõm nón rỗng (Ảnh 9 & 10 trùng nhau → gộp H9)",
        1340
      ),
    },
    { name: "sheet_hairs_fitted_showcase.png", w: 1920, h: 1520, html: sheetFittedShowcaseHtml() },
  ];
  try {
    for (const j of jobs) {
      const page = await browser.newPage({ viewport: { width: j.w, height: j.h }, deviceScaleFactor: 1 });
      await page.setContent(j.html, { waitUntil: "load" });
      await page.waitForTimeout(80);
      const outPath = path.join(PREV_DIR, j.name);
      await page.screenshot({ path: outPath, type: "png" });
      await page.close();
      console.log(`[sheet] Saved ${j.name} (${j.w}x${j.h}, ${(fs.statSync(outPath).size / 1024).toFixed(1)} KB)`);
    }
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error("[sheet] ERROR:", err);
  process.exit(1);
});
