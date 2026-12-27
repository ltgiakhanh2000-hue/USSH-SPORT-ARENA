/**
 * Composes 4 high-resolution annotated contact sheets for the v6 Hair Catalog (11 Active Styles):
 *   1. sheet_freeuse_v3_split.png      (F4 golden benchmark + HD1/HD2 detached anatomical heads)
 *   2. sheet_hairs_v3_01_to_05.png     (6 New Distinct Male Styles M1-M6: Front/Right/Back/Fitted 3-4/Side 90°/Cavity)
 *   3. sheet_hairs_v3_06_to_09.png     (4 Approved Sculpted Female Styles H6-H9)
 *   4. sheet_hairs_v3_fitted_all.png   (All 11 Active Modular Hairstyles: F4 + M1-M6 + H6-H9 fitted via hair_socket)
 */

import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright-core");

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PREV_DIR = path.resolve(__dirname, "..", "previews", "hairs");
const RAW_V3 = path.join(PREV_DIR, "raw");
const RAW_FU = path.join(PREV_DIR, "raw_freeuse");
const CHROME_PATH = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";

const fuMeta = JSON.parse(fs.readFileSync(path.join(RAW_FU, "freeuse_meta.json"), "utf8"));
const hMeta = JSON.parse(fs.readFileSync(path.join(RAW_V3, "hairs_meta.json"), "utf8"));
const maleStyles = hMeta.filter((h) => h.target === "male");
const femaleStyles = hMeta.filter((h) => h.target === "female");

function imgUri(dir, name) {
  return "data:image/png;base64," + fs.readFileSync(path.join(dir, name)).toString("base64");
}

const BASE_CSS = `
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { font-family: "Segoe UI", Arial, sans-serif; background: #F4F7FB; color: #1A2B4C; overflow: hidden; }
  .sheet { display: flex; flex-direction: column; width: 100%; height: 100%; padding: 24px 28px 18px; }
  .header { display: flex; align-items: flex-end; justify-content: space-between; padding-bottom: 12px; border-bottom: 2px solid #DCE4F0; margin-bottom: 14px; }
  .kicker { font-size: 11px; font-weight: 800; letter-spacing: 0.10em; color: #2B74C7; text-transform: uppercase; margin-bottom: 3px; }
  .title { font-size: 24px; font-weight: 800; color: #152544; letter-spacing: -0.015em; }
  .subtitle { font-size: 12px; color: #526485; margin-top: 2px; }
  .pills { display: flex; gap: 8px; }
  .pill { font-size: 11px; font-weight: 700; padding: 5px 12px; border-radius: 999px; background: #E7F0FC; color: #1E5AA8; border: 1px solid #C8DCF6; white-space: nowrap; }
  .pill.dark { background: #1A2B4C; color: #F5F7FA; border-color: #1A2B4C; }
  .footer { margin-top: auto; padding-top: 10px; border-top: 1px solid #DCE4F0; display: flex; justify-content: space-between; align-items: center; font-size: 11px; color: #5C6F90; }
  .cell { position: relative; background: #CBD3DE; border-radius: 10px; border: 1px solid #BAC6D6; overflow: hidden; display: flex; align-items: center; justify-content: center; }
  .cell img { width: 100%; height: 100%; object-fit: contain; display: block; }
  .tag { position: absolute; top: 6px; left: 50%; transform: translateX(-50%); background: rgba(21,37,68,0.88); color: #fff; font-size: 9.5px; font-weight: 800; letter-spacing: 0.05em; padding: 2px 9px; border-radius: 999px; white-space: nowrap; }
  .tag.cav { background: rgba(19, 123, 140, 0.92); }
  .tag.fit { background: rgba(27, 108, 66, 0.92); }
  .tag.gold { background: rgba(180, 83, 9, 0.92); }
`;

function sheetGoldenAndHeadsHtml() {
  const hairCols = [
    ["front", "FRONT", ""],
    ["back", "BACK", ""],
    ["cavity", "HOLLOW CAVITY", "cav"],
    ["fitted", "FITTED 3/4", "fit"],
    ["fitted_side", "FITTED SIDE (90°)", "fit"],
  ];
  const headCols = [
    ["front", "FRONT", ""],
    ["threeq", "3/4", ""],
    ["side", "SIDE (90°)", ""],
    ["back", "BACK", ""],
    ["top", "TOP (+Z)", ""],
  ];

  const hairRows = fuMeta.hairs.map((it) => `
    <div style="background:#fff;border:1px solid #D5DFEC;border-radius:12px;padding:10px 12px;display:grid;grid-template-columns:270px 1fr;gap:14px;align-items:center;">
      <div style="display:flex;flex-direction:column;gap:5px;padding:2px 6px;">
        <div style="display:flex;align-items:center;gap:8px;">
          <span style="background:#B45309;color:#fff;font-size:12px;font-weight:800;padding:3px 10px;border-radius:6px;">${it.code}</span>
          <span style="font-size:11px;font-weight:800;color:#137B8C;text-transform:uppercase;">♀ Chuẩn vàng</span>
        </div>
        <div style="font-size:13.5px;font-weight:800;color:#152544;line-height:1.25;">${it.label}</div>
        <div style="font-size:10px;color:#526485;word-break:break-all;"><code>${it.slug}.glb</code></div>
        <div style="font-size:10.5px;color:#3F5376;line-height:1.5;margin-top:2px;">
          • Nguồn: <b>${it.source}</b><br/>
          • Triangles: <b>${it.tris.toLocaleString("en-US")}</b> • <b>${it.glb_kb.toFixed(1)} KB</b><br/>
          • Khối: <b>components=1 • open=0</b><br/>
          • Màu: <b>Đen mịn (#141317)</b> • Có hõm nón
        </div>
      </div>
      <div style="display:grid;grid-template-columns:repeat(5,1fr);gap:10px;">
        ${hairCols.map(([k, lbl, cls]) => `<div class="cell" style="height:245px;"><img src="${imgUri(RAW_FU, `${it.slug}_${k}.png`)}" /><div class="tag ${cls}">${lbl}</div></div>`).join("")}
      </div>
    </div>`).join("");

  const headRows = fuMeta.heads.map((hd) => `
    <div style="background:#fff;border:1px solid #D5DFEC;border-radius:12px;padding:10px 12px;display:grid;grid-template-columns:270px 1fr;gap:14px;align-items:center;">
      <div style="display:flex;flex-direction:column;gap:5px;padding:2px 6px;">
        <div style="display:flex;align-items:center;gap:8px;">
          <span style="background:#137B8C;color:#fff;font-size:11.5px;font-weight:800;padding:3px 9px;border-radius:6px;">${hd.code}</span>
          <span style="font-size:10.5px;font-weight:800;color:#15803D;">OPEN SCALP: ${hd.open_scalp_edges}</span>
        </div>
        <div style="font-size:13px;font-weight:800;color:#152544;line-height:1.25;">${hd.label}</div>
        <div style="font-size:10px;color:#526485;"><code>heads/${hd.slug}.glb</code></div>
        <div style="font-size:10.5px;color:#3F5376;">• <b>${hd.tris.toLocaleString("en-US")}</b> tris • <b>${hd.glb_kb.toFixed(1)} KB</b></div>
      </div>
      <div style="display:grid;grid-template-columns:repeat(5,1fr);gap:10px;">
        ${headCols.map(([k, lbl, cls]) => `<div class="cell" style="height:210px;background:#BDC7D6;"><img src="${imgUri(RAW_FU, `${hd.slug}_${k}.png`)}" /><div class="tag ${cls}">${lbl}</div></div>`).join("")}
      </div>
    </div>`).join("");

  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>${BASE_CSS}
    html,body{width:2160px;height:940px;}
  </style></head><body><div class="sheet">
    <div class="header">
      <div>
        <div class="kicker">Golden Benchmark &amp; Detached Anatomical Skulls — Sheet 01 / 04</div>
        <div class="title">Chuẩn Vàng Tóc Nữ (F4) &amp; 2 Đầu Khối Sọ Giải Phẫu (HD1–HD2)</div>
        <div class="subtitle">F4 giữ nguyên làm chuẩn mượt mà cho toàn dự án • HD1–HD2 tái sử dụng đầu không tóc (0 open scalp edges)</div>
      </div>
      <div class="pills">
        <span class="pill" style="background:#FEF3C7;color:#92400E;border-color:#FDE68A;">F4 GOLDEN BENCHMARK</span>
        <span class="pill dark">0 OPEN SCALP EDGES</span>
      </div>
    </div>
    <div style="display:flex;flex-direction:column;gap:10px;">${hairRows}</div>
    <div style="font-size:11px;font-weight:800;color:#137B8C;letter-spacing:0.08em;text-transform:uppercase;margin:14px 0 6px;">2 Đầu Không Tóc Đã Tách Để Tái Sử Dụng (assets-src/blender/scenes/heads/ &amp; apps/web/public/assets/models/heads/)</div>
    <div style="display:flex;flex-direction:column;gap:10px;">${headRows}</div>
    <div class="footer">
      <div>F4 xuất tại apps/web/public/assets/models/hairs/ • HD1–HD2 xuất tại apps/web/public/assets/models/heads/</div>
      <div style="font-weight:700;color:#2B74C7;">Velvety-Satin Black • R=0.54 / Spec=0.25</div>
    </div>
  </div></body></html>`;
}

function sheetMaleCatalogHtml() {
  const cols = [
    ["front", "FRONT", ""],
    ["right", "RIGHT", ""],
    ["back", "BACK", ""],
    ["fitted", "FITTED 3/4", "fit"],
    ["fitted_side", "FITTED SIDE 90°", "fit"],
    ["cavity", "HOLLOW CAVITY", "cav"],
  ];
  const rows = maleStyles.map((it) => `
    <div style="background:#fff;border:1px solid #D5DFEC;border-radius:12px;padding:9px 12px;display:grid;grid-template-columns:250px 1fr;gap:12px;align-items:center;">
      <div style="display:flex;flex-direction:column;gap:5px;padding:2px 6px;">
        <div style="display:flex;align-items:center;gap:8px;">
          <span style="background:#1A2B4C;color:#fff;font-size:12px;font-weight:800;padding:3px 10px;border-radius:6px;">${it.code}</span>
          <span style="font-size:11px;font-weight:800;color:#2B74C7;text-transform:uppercase;">♂ Nam</span>
        </div>
        <div style="font-size:13.5px;font-weight:800;color:#152544;line-height:1.25;">${it.label}</div>
        <div style="font-size:10px;color:#526485;word-break:break-all;"><code>${it.slug}.glb</code></div>
        <div style="margin-top:2px;font-size:10.5px;color:#3F5376;line-height:1.5;">
          • Triangles: <b>${it.tris.toLocaleString("en-US")}</b> • <b>${it.glb_kb.toFixed(1)} KB</b><br/>
          • Khối / Lỗ: <b>comps=${it.components ?? 1} • open=${it.open_edges ?? 0}</b><br/>
          • Độ phồng đỉnh: <b>+${(it.crown_loft_cm ?? 0).toFixed(2)} cm</b>
        </div>
      </div>
      <div style="display:grid;grid-template-columns:repeat(6,1fr);gap:8px;">
        ${cols.map(([k, lbl, cls]) => `<div class="cell" style="height:224px;"><img src="${imgUri(RAW_V3, `${it.slug}_${k}.png`)}" /><div class="tag ${cls}">${lbl}</div></div>`).join("")}
      </div>
    </div>`).join("");

  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>${BASE_CSS}
    html,body{width:2360px;height:1690px;}
  </style></head><body><div class="sheet">
    <div class="header">
      <div>
        <div class="kicker">Redesigned Male Barbershop Collection — Sheet 02 / 04 (v6 Strand-Flow &amp; Gravity Drape)</div>
        <div class="title">M1–M6: 6 Kiểu Tóc Nam Đặc Trưng (Ivy League · Side Part · Undercut · Layer Hàn Quốc · Mullet · Short Quiff)</div>
        <div class="subtitle">Điêu khắc nguyên khối liền mạch (components=1) + gợn lọn nhẹ theo đúng hướng chải từng kiểu + kiểm tra góc nghiêng 90° không hở sọ</div>
      </div>
      <div class="pills">
        <span class="pill">STRAND-FLOW GUIDE CARVING</span>
        <span class="pill dark">F4 SMOOTHNESS V6</span>
      </div>
    </div>
    <div style="display:flex;flex-direction:column;gap:10px;flex:1;">${rows}</div>
    <div class="footer">
      <div>Voxel Remesh Fusion → Multi-Pass Smooth → Directional Strand-Flow Carving → Hollow Cavity Boolean (+2.6 mm) • Đen mịn R=0.54 / Spec=0.25</div>
      <div style="font-weight:700;color:#2B74C7;">Exported glTF Y-up → apps/web/public/assets/models/hairs/</div>
    </div>
  </div></body></html>`;
}

function sheetFemaleCatalogHtml() {
  const cols = [
    ["front", "FRONT", ""],
    ["right", "RIGHT", ""],
    ["back", "BACK", ""],
    ["left", "LEFT", ""],
    ["cavity", "HOLLOW CAVITY", "cav"],
  ];
  const rows = femaleStyles.map((it) => `
    <div style="background:#fff;border:1px solid #D5DFEC;border-radius:12px;padding:10px 12px;display:grid;grid-template-columns:255px 1fr;gap:14px;align-items:center;">
      <div style="display:flex;flex-direction:column;gap:6px;padding:4px 6px;">
        <div style="display:flex;align-items:center;gap:8px;">
          <span style="background:#137B8C;color:#fff;font-size:12px;font-weight:800;padding:3px 10px;border-radius:6px;">${it.code}</span>
          <span style="font-size:11px;font-weight:800;color:#137B8C;text-transform:uppercase;">♀ Nữ</span>
        </div>
        <div style="font-size:13.5px;font-weight:800;color:#152544;line-height:1.25;">${it.label}</div>
        <div style="font-size:10px;color:#526485;word-break:break-all;"><code>${it.slug}.glb</code></div>
        <div style="margin-top:3px;font-size:10.5px;color:#3F5376;line-height:1.55;">
          • Triangles: <b>${it.tris.toLocaleString("en-US")}</b><br/>
          • Dung lượng: <b>${it.glb_kb.toFixed(1)} KB</b><br/>
          • Khối / Lỗ hở: <b>comps=${it.components ?? 1} • open=${it.open_edges ?? 0}</b><br/>
          • Độ phồng đỉnh: <b>+${(it.crown_loft_cm ?? 0).toFixed(2)} cm</b>
        </div>
      </div>
      <div style="display:grid;grid-template-columns:repeat(5,1fr);gap:10px;">
        ${cols.map(([k, lbl, cls]) => `<div class="cell" style="height:242px;"><img src="${imgUri(RAW_V3, `${it.slug}_${k}.png`)}" /><div class="tag ${cls}">${lbl}</div></div>`).join("")}
      </div>
    </div>`).join("");

  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>${BASE_CSS}
    html,body{width:2160px;height:1300px;}
  </style></head><body><div class="sheet">
    <div class="header">
      <div>
        <div class="kicker">Approved Female Collection — Sheet 03 / 04 (v5 Bell Drape)</div>
        <div class="title">H6–H9: 4 Kiểu Tóc Nữ Đã Duyệt (Chuẩn F4 Sculpted-Volume)</div>
        <div class="subtitle">Giữ nguyên toàn bộ thiết kế tóc nữ đã được người dùng duyệt • Mép dày kín nước + dây buộc mat_accent</div>
      </div>
      <div class="pills">
        <span class="pill">APPROVED BY USER</span>
        <span class="pill dark">F4 BELL DRAPE</span>
      </div>
    </div>
    <div style="display:flex;flex-direction:column;gap:12px;flex:1;">${rows}</div>
    <div class="footer">
      <div>Đã giữ nguyên F4 + H6–H9 • Tất cả attach trực tiếp qua node hair_socket</div>
      <div style="font-weight:700;color:#2B74C7;">Exported glTF Y-up → apps/web/public/assets/models/hairs/</div>
    </div>
  </div></body></html>`;
}

function sheetFittedAllHtml() {
  const all = [
    ...fuMeta.hairs.map((h) => ({ ...h, dir: RAW_FU })),
    ...maleStyles.map((h) => ({ ...h, dir: RAW_V3 })),
    ...femaleStyles.map((h) => ({ ...h, dir: RAW_V3 })),
  ];
  const cards = all.map((it) => `
    <div style="background:#fff;border:1px solid #D5DFEC;border-radius:10px;padding:8px;display:flex;flex-direction:column;gap:5px;">
      <div class="cell" style="height:268px;background:#B7C4D6;"><img src="${imgUri(it.dir, `${it.slug}_fitted.png`)}" />
        <div class="tag ${it.code === "F4" ? "gold" : ""}" style="${it.code === "F4" ? "" : `background:${it.target === "male" ? "rgba(26,43,76,0.92)" : "rgba(19,123,140,0.92)"};`}">${it.code} • ${it.slug}</div>
      </div>
      <div style="display:flex;justify-content:space-between;align-items:center;padding:0 2px;gap:6px;">
        <div style="font-size:11.5px;font-weight:800;color:#152544;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${it.label}</div>
        <div style="font-size:10px;color:#526485;white-space:nowrap;"><b>${it.tris.toLocaleString("en-US")}</b>t • <b>${it.glb_kb.toFixed(0)}KB</b></div>
      </div>
    </div>`).join("");

  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>${BASE_CSS}
    html,body{width:2100px;height:1120px;}
  </style></head><body><div class="sheet">
    <div class="header">
      <div>
        <div class="kicker">Master Fitted Verification — Sheet 04 / 04 (11 Active Modular Hairstyles)</div>
        <div class="title">Kiểm Chứng Toàn Bộ 11 Kiểu Tóc Đen Hiện Hành (F4 + M1–M6 Nam v6 + H6–H9 Nữ v5)</div>
        <div class="subtitle">Đối chiếu trực tiếp độ mượt chuẩn F4 với 6 kiểu nam đặc trưng &amp; 4 kiểu nữ đã duyệt • Gắn qua node <code>hair_socket</code></div>
      </div>
      <div class="pills">
        <span class="pill" style="background:#FEF3C7;color:#92400E;border-color:#FDE68A;">F4: CHUẨN VÀNG</span>
        <span class="pill dark">M1–M6: NAM V6 • H6–H9: NỮ V5</span>
      </div>
    </div>
    <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:12px;flex:1;">${cards}</div>
    <div class="footer">
      <div>11 file .blend &amp; .glb độc lập, màu đen mịn đồng bộ, không ghi đè file gốc</div>
      <div style="font-weight:700;color:#2B74C7;">Ready for Three.js / R3F runtime hair customization</div>
    </div>
  </div></body></html>`;
}

async function renderSheet(browser, html, width, height, outName) {
  const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: 1 });
  await page.setContent(html, { waitUntil: "load" });
  const outPath = path.join(PREV_DIR, outName);
  await page.screenshot({ path: outPath, fullPage: false });
  await page.close();
  console.log("Saved:", outPath);
}

async function main() {
  const browser = await chromium.launch({
    executablePath: CHROME_PATH,
    headless: true,
    args: ["--no-sandbox", "--disable-gpu"],
  });
  try {
    await renderSheet(browser, sheetGoldenAndHeadsHtml(), 2160, 940, "sheet_freeuse_v3_split.png");
    await renderSheet(browser, sheetMaleCatalogHtml(), 2360, 1690, "sheet_hairs_v3_01_to_05.png");
    await renderSheet(browser, sheetFemaleCatalogHtml(), 2160, 1300, "sheet_hairs_v3_06_to_09.png");
    await renderSheet(browser, sheetFittedAllHtml(), 2100, 1120, "sheet_hairs_v3_fitted_all.png");
  } finally {
    await browser.close();
  }
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
