/**
 * Composes 5 high-resolution annotated character preview sheets (v9 — Complete Redesign)
 * using playwright-core + local Chrome with crisp "Segoe UI" Vietnamese typography.
 *
 * Outputs into assets-src/blender/previews/characters/:
 *   - sheet_01_overview_comparison.png    (1920x1120)
 *   - sheet_02_male_turnaround_annotated.png (2160x1260)
 *   - sheet_03_male_closeups_annotated.png   (1920x1080)
 *   - sheet_04_female_turnaround_annotated.png (2160x1260)
 *   - sheet_05_female_closeups_annotated.png   (1920x1080)
 */

import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright-core");

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PREV_DIR = path.resolve(__dirname, "..", "previews", "characters");
const RAW_DIR = path.join(PREV_DIR, "raw");
const CHROME_PATH = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";

const audit = JSON.parse(fs.readFileSync(path.join(RAW_DIR, "audit.json"), "utf8"));
const anchors = JSON.parse(fs.readFileSync(path.join(RAW_DIR, "anchors.json"), "utf8"));

function imgUri(name) {
  return "data:image/png;base64," + fs.readFileSync(path.join(RAW_DIR, name)).toString("base64");
}

const PALETTE_SWATCHES = [
  { name: "USSH Blue", hex: "#2B74C7" },
  { name: "Sky Teal", hex: "#1EA5E4" },
  { name: "Navy Dark", hex: "#1A2B4C" },
  { name: "Polo White", hex: "#F5F7FA" },
  { name: "Warm Cream", hex: "#EFECE6" },
  { name: "Shadow Tint", hex: "#7A8FB8" },
  { name: "Skin Warm", hex: "#F5CCB0" },
  { name: "Hair Dark", hex: "#1B1513" },
  { name: "Sole Slate", hex: "#8C98AC" },
];

const MAT_SLOTS = [
  { slot: "mat_skin", color: "#F2C4A0", rough: "0.58", desc: "Da ấm + lông mày/má/môi + mí mảnh" },
  { slot: "mat_eye", color: "#6A3E20", rough: "0.08", desc: "Nhãn cầu 3D gốc tròn mượt + catchlight" },
  { slot: "mat_hair", color: "#1B1513", rough: "0.54", desc: "Tóc modular Quaternius (normal dịu Pixar)" },
  { slot: "mat_uniform_top", color: "#2B74C7", rough: "0.78", desc: "Áo polo cắt phẳng (logo_vnu thật)" },
  { slot: "mat_uniform_bottom", color: "#1E2B46", rough: "0.78", desc: "Quần thể thao dáng suông xanh than" },
  { slot: "mat_shoes", color: "#7FC6E8", rough: "0.48", desc: "Giày thể thao sóng xanh, đế Z = 0" },
  { slot: "mat_accent", color: "#159088", rough: "0.62", desc: "Cổ bẻ mỏng, viền tay, khuy nhỏ, dây giày" },
];

const MAT_DOT_COLORS = {
  hair: "#1B1513",
  skin: "#C97D52",
  eye: "#6A3E20",
  top: "#2B74C7",
  bot: "#1E2B46",
  shoes: "#3EA3D8",
  accent: "#159088",
};

const BASE_CSS = `
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    font-family: "Segoe UI", Arial, sans-serif;
    background: #F4F7FB;
    color: #1A2B4C;
    overflow: hidden;
  }
  .sheet { display: flex; flex-direction: column; width: 100%; height: 100%; padding: 24px 28px 18px; }
  .header { display: flex; align-items: flex-end; justify-content: space-between; padding-bottom: 12px; border-bottom: 2px solid #DCE4F0; margin-bottom: 16px; }
  .kicker { font-size: 11px; font-weight: 800; letter-spacing: 0.10em; color: #2B74C7; text-transform: uppercase; margin-bottom: 3px; }
  .title { font-size: 26px; font-weight: 800; color: #152544; letter-spacing: -0.015em; }
  .subtitle { font-size: 12.5px; color: #526485; margin-top: 2px; }
  .pills { display: flex; gap: 8px; }
  .pill { font-size: 11.5px; font-weight: 700; padding: 5px 12px; border-radius: 999px; background: #E7F0FC; color: #1E5AA8; border: 1px solid #C8DCF6; }
  .pill.dark { background: #1A2B4C; color: #F5F7FA; border-color: #1A2B4C; }
  .footer { margin-top: auto; padding-top: 10px; border-top: 1px solid #DCE4F0; display: flex; justify-content: space-between; align-items: center; font-size: 11px; color: #5C6F90; }
  .legend { display: flex; gap: 14px; align-items: center; }
  .leg-item { display: flex; align-items: center; gap: 5px; font-weight: 600; color: #2A3D5F; }
  .dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
  .panel { position: relative; background: #E7ECF3; border-radius: 14px; border: 1px solid #D1DBE8; overflow: hidden; }
  .panel img { width: 100%; height: 100%; object-fit: cover; display: block; }
  .panel-badge {
    position: absolute; top: 10px; left: 50%; transform: translateX(-50%);
    background: rgba(21, 37, 68, 0.88); color: #fff; font-size: 10.5px; font-weight: 800;
    letter-spacing: 0.06em; padding: 4px 12px; border-radius: 999px; white-space: nowrap;
  }
  .callout {
    position: absolute; display: flex; flex-direction: column; gap: 1px;
    background: rgba(255,255,255,0.94); border: 1px solid #C8D4E5;
    border-radius: 7px; padding: 4px 7px; box-shadow: 0 3px 10px rgba(21,37,68,0.10);
    max-width: 170px; z-index: 4;
  }
  .callout-top { display: flex; align-items: center; gap: 5px; }
  .code {
    font-size: 9.5px; font-weight: 800; color: #fff; padding: 1px 5px;
    border-radius: 4px; letter-spacing: 0.02em; flex-shrink: 0;
  }
  .cname { font-size: 9.5px; font-weight: 700; color: #1A2B4C; white-space: nowrap; }
  .clabel { font-size: 8.8px; color: #526485; line-height: 1.18; }
`;

function buildFooter(note) {
  const legendHtml = MAT_SLOTS.map(
    (s) => `<span class="leg-item"><span class="dot" style="background:${s.color}"></span>${s.slot}</span>`
  ).join("");
  return `<div class="footer"><div class="legend">${legendHtml}</div><div style="font-weight:700;color:#2B74C7;">${note}</div></div>`;
}

function buildPanelHtml({ imgName, badge, panelW, panelH, rawW, rawH, callouts, anchorKey }) {
  const pts = anchors[anchorKey] || {};
  const scaleX = panelW / rawW;
  const scaleY = panelH / rawH;
  const lines = [];
  const boxes = [];

  for (const c of callouts) {
    const p = pts[c.anchor];
    if (!p) continue;
    const ax = p[0] * scaleX;
    const ay = p[1] * scaleY;
    const isLeft = c.side === "left";
    const bx = isLeft ? 10 : panelW - 10;
    const by = c.y * panelH;
    const lx = isLeft ? 132 : panelW - 132;
    const color = MAT_DOT_COLORS[c.kind] || "#2B74C7";

    lines.push(
      `<polyline points="${ax.toFixed(1)},${ay.toFixed(1)} ${lx.toFixed(1)},${by.toFixed(1)} ${bx.toFixed(1)},${by.toFixed(1)}" fill="none" stroke="#FFFFFF" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round" opacity="0.92"/>` +
      `<polyline points="${ax.toFixed(1)},${ay.toFixed(1)} ${lx.toFixed(1)},${by.toFixed(1)} ${bx.toFixed(1)},${by.toFixed(1)}" fill="none" stroke="${color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>` +
      `<circle cx="${ax.toFixed(1)}" cy="${ay.toFixed(1)}" r="4.6" fill="${color}" stroke="#FFFFFF" stroke-width="1.8"/>`
    );

    const posStyle = isLeft
      ? `left:10px; top:${(by - 15).toFixed(1)}px;`
      : `right:10px; top:${(by - 15).toFixed(1)}px;`;
    boxes.push(
      `<div class="callout" style="${posStyle}">
        <div class="callout-top">
          <span class="code" style="background:${color}">${c.code}</span>
          <span class="cname">${c.name}</span>
        </div>
        <div class="clabel">${c.label}</div>
      </div>`
    );
  }

  return `
    <div class="panel" style="width:${panelW}px;height:${panelH}px;">
      <img src="${imgUri(imgName)}" />
      <svg style="position:absolute;inset:0;width:100%;height:100%;z-index:3;pointer-events:none;" viewBox="0 0 ${panelW} ${panelH}">${lines.join("")}</svg>
      <div class="panel-badge">${badge}</div>
      ${boxes.join("")}
    </div>
  `;
}

function sheet01Html() {
  const m = audit.male;
  const f = audit.female;
  const duo = anchors.duo_overview;
  const pw = 1230, ph = 918;
  const sx = pw / 1360, sy = ph / 1080;

  const mTopY = duo.male.ruler_head_top[1] * sy;
  const mBotY = duo.male.ruler_ground[1] * sy;
  const mMidY = (mTopY + mBotY) * 0.5;
  const mX = duo.male.ruler_head_top[0] * sx;

  const fTopY = duo.female.ruler_head_top[1] * sy;
  const fBotY = duo.female.ruler_ground[1] * sy;
  const fX = duo.female.ruler_head_top[0] * sx;

  const swatchHtml = PALETTE_SWATCHES.map(
    (sw) => `<div style="display:flex;align-items:center;gap:8px;background:#F7F9FC;border:1px solid #DDE5F0;border-radius:8px;padding:6px 8px;">
      <div style="width:24px;height:24px;border-radius:6px;background:${sw.hex};border:1px solid rgba(0,0,0,0.08);flex-shrink:0;"></div>
      <div><div style="font-size:10.5px;font-weight:700;color:#1A2B4C;">${sw.name}</div><div style="font-size:9.5px;color:#5C6F90;">${sw.hex}</div></div>
    </div>`
  ).join("");

  const matRows = MAT_SLOTS.map(
    (s) => `<tr>
      <td style="padding:4px 0;font-weight:700;color:#1A2B4C;"><span class="dot" style="background:${s.color};margin-right:6px;"></span>${s.slot}</td>
      <td style="padding:4px 6px;color:#2B74C7;font-weight:700;">${s.rough}</td>
      <td style="padding:4px 0;color:#526485;">${s.desc}</td>
    </tr>`
  ).join("");

  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>${BASE_CSS}
    html,body{width:1920px;height:1120px;}
    .grid{display:grid;grid-template-columns:1230px 1fr;gap:20px;flex:1;min-height:0;}
    .card{background:#fff;border:1px solid #D5DFEC;border-radius:12px;padding:14px 16px;box-shadow:0 2px 8px rgba(21,37,68,0.04);}
    .card-h{font-size:11px;font-weight:800;letter-spacing:0.08em;color:#2B74C7;text-transform:uppercase;margin-bottom:10px;}
  </style></head><body><div class="sheet">
    <div class="header">
      <div>
        <div class="kicker">USSH Virtual Sports Arena — Character Design Sheet 01 / 05 (v9 Complete Redesign)</div>
        <div class="title">Tổng quan So sánh 2 Nhân vật Sinh viên Nam / Nữ (VNU-HCM)</div>
        <div class="subtitle">Lông mày liền mạch (hết xếp lớp) • Cổ bẻ mỏng 2.8mm ôm sát • Viền tay &amp; gấu áo cắt phẳng • Quần thể thao suông • Logo thật</div>
      </div>
      <div class="pills">
        <span class="pill">NAM: ${m.height_m.toFixed(2)} m • ${m.tris.toLocaleString("en-US")} tris</span>
        <span class="pill">NỮ: ${f.height_m.toFixed(2)} m • ${f.tris.toLocaleString("en-US")} tris</span>
        <span class="pill dark">GROUNDED Z = 0.000</span>
      </div>
    </div>

    <div class="grid">
      <div class="panel" style="width:${pw}px;height:${ph}px;">
        <img src="${imgUri("duo_overview.png")}" />
        <svg style="position:absolute;inset:0;width:100%;height:100%;" viewBox="0 0 ${pw} ${ph}">
          <line x1="150" y1="${mBotY.toFixed(1)}" x2="1080" y2="${mBotY.toFixed(1)}" stroke="#152544" stroke-width="2" opacity="0.65"/>
          <line x1="168" y1="${mTopY.toFixed(1)}" x2="168" y2="${mBotY.toFixed(1)}" stroke="#1A2B4C" stroke-width="2"/>
          <line x1="158" y1="${mTopY.toFixed(1)}" x2="178" y2="${mTopY.toFixed(1)}" stroke="#1A2B4C" stroke-width="2"/>
          <line x1="158" y1="${mMidY.toFixed(1)}" x2="178" y2="${mMidY.toFixed(1)}" stroke="#1A2B4C" stroke-width="2"/>
          <line x1="158" y1="${mBotY.toFixed(1)}" x2="178" y2="${mBotY.toFixed(1)}" stroke="#1A2B4C" stroke-width="2"/>
          <line x1="178" y1="${mTopY.toFixed(1)}" x2="${mX.toFixed(1)}" y2="${mTopY.toFixed(1)}" stroke="#2B74C7" stroke-width="1.5" stroke-dasharray="6,5"/>
          <line x1="${fX.toFixed(1)}" y1="${fTopY.toFixed(1)}" x2="1062" y2="${fTopY.toFixed(1)}" stroke="#159088" stroke-width="1.5" stroke-dasharray="6,5"/>
          <text x="168" y="${(mTopY - 14).toFixed(1)}" text-anchor="middle" font-size="11.5" font-weight="800" fill="#2B74C7">HEIGHT (m)</text>
          <text x="150" y="${(mTopY + 4).toFixed(1)}" text-anchor="end" font-size="11.5" font-weight="700" fill="#152544">${m.height_m.toFixed(2)}m</text>
          <text x="150" y="${(mMidY + 4).toFixed(1)}" text-anchor="end" font-size="11.5" font-weight="700" fill="#152544">${(m.height_m * 0.5).toFixed(2)}m</text>
          <text x="150" y="${(mBotY + 4).toFixed(1)}" text-anchor="end" font-size="11.5" font-weight="700" fill="#152544">0.00m</text>
          <text x="1072" y="${(fTopY + 4).toFixed(1)}" font-size="11.5" font-weight="800" fill="#159088">${f.height_m.toFixed(2)} m</text>
          <text x="1090" y="${(mBotY + 4).toFixed(1)}" font-size="11.5" font-weight="800" fill="#152544">0.00 m (Z=0)</text>
        </svg>
        <div style="position:absolute;left:${(mX - 102).toFixed(1)}px;top:${(mTopY - 58).toFixed(1)}px;background:#1A2B4C;color:#fff;padding:7px 14px;border-radius:999px;text-align:center;box-shadow:0 4px 12px rgba(21,37,68,0.22);">
          <div style="font-size:12px;font-weight:800;">NAM • char_student_male</div>
          <div style="font-size:10px;opacity:0.86;">${m.height_m.toFixed(2)}m • ${m.tris.toLocaleString("en-US")} tris • ${m.glb_mb.toFixed(3)} MB</div>
        </div>
        <div style="position:absolute;left:${(fX - 108).toFixed(1)}px;top:${(fTopY - 58).toFixed(1)}px;background:#137B8C;color:#fff;padding:7px 14px;border-radius:999px;text-align:center;box-shadow:0 4px 12px rgba(19,123,140,0.22);">
          <div style="font-size:12px;font-weight:800;">NỮ • char_student_female</div>
          <div style="font-size:10px;opacity:0.90;">${f.height_m.toFixed(2)}m • ${f.tris.toLocaleString("en-US")} tris • ${f.glb_mb.toFixed(3)} MB</div>
        </div>
      </div>

      <div style="display:flex;flex-direction:column;gap:14px;">
        <div class="card">
          <div class="card-h">Master Harmonized Palette (Art Bible)</div>
          <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:8px;">${swatchHtml}</div>
        </div>

        <div class="card">
          <div class="card-h">7 Material Slots Bắt buộc (CONTRACT.md)</div>
          <table style="width:100%;border-collapse:collapse;font-size:11px;">
            <tr style="border-bottom:1px solid #DDE5F0;text-align:left;font-size:10px;color:#5C6F90;">
              <th style="padding-bottom:4px;">MATERIAL SLOT</th><th style="padding:0 6px 4px;">ROUGH</th><th style="padding-bottom:4px;">GHI CHÚ</th>
            </tr>
            ${matRows}
          </table>
        </div>

        <div class="card" style="flex:1;">
          <div class="card-h">Kiểm định Rigging &amp; Export (glTF Y-Up)</div>
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:10px;">
            <div style="background:#F2F6FC;border-radius:8px;padding:10px;font-size:11px;line-height:1.5;">
              <div style="font-weight:800;color:#1A2B4C;margin-bottom:3px;">♂ NAM (char_student_male)</div>
              Tóc: <b>Hair_SimpleParted</b><br/>
              Armature: <b>${m.armature}</b> (${m.bone_count} xương)<br/>
              Max weight/vert: <b>${m.max_bone_influences} / 4</b><br/>
              Triangles: <b>${m.tris.toLocaleString("en-US")}</b> tris<br/>
              GLB: <b>${m.glb_mb.toFixed(3)} MB</b> (≤ 2.5 MB)
            </div>
            <div style="background:#EFF8FA;border-radius:8px;padding:10px;font-size:11px;line-height:1.5;">
              <div style="font-weight:800;color:#137B8C;margin-bottom:3px;">♀ NỮ (char_student_female)</div>
              Tóc: <b>Hair_Long</b><br/>
              Armature: <b>${f.armature}</b> (${f.bone_count} xương)<br/>
              Max weight/vert: <b>${f.max_bone_influences} / 4</b><br/>
              Triangles: <b>${f.tris.toLocaleString("en-US")}</b> tris<br/>
              GLB: <b>${f.glb_mb.toFixed(3)} MB</b> (≤ 2.5 MB)
            </div>
          </div>
          <div style="font-size:11px;color:#3F5376;line-height:1.5;">
            ✓ Đã bỏ hoàn toàn lông mày 3D nổi &amp; dải mí đen dày — chỉ giữ 1 cặp lông mày vẽ liền mạch + mí mảnh 1 vòng.<br/>
            ✓ Cổ bẻ polo mỏng 2.8mm ôm sát vai ngực, mũi cổ nhọn chạm trụ trắng &amp; 2 khuy nhỏ (chuẩn ảnh dongphuc-ao2.jpg).<br/>
            ✓ Cắt bisect_plane phẳng tuyệt đối cho gấu áo, viền tay ngắn và lai quần; mắt 3D gốc không decimate.
          </div>
        </div>

        <div style="background:#1A2B4C;color:#fff;border-radius:12px;padding:12px 16px;">
          <div style="font-size:10.5px;font-weight:800;color:#7CD4F0;letter-spacing:0.06em;margin-bottom:4px;">CÁCH GỌI TÊN ĐỂ YÊU CẦU CHỈNH SỬA</div>
          <div style="font-size:11.5px;line-height:1.45;">Dùng các mã <b>[M1–M10]</b>, <b>[F1–F10]</b> hoặc tên <code>char_*</code> / <code>mat_*</code> ở 4 sheet tiếp theo để mô tả chính xác bộ phận cần sửa.</div>
        </div>
      </div>
    </div>
    ${buildFooter("v9 Redesign • Human Base v1.4.1 • Integrated Brows • Sleek 2.8mm Collar • Bisected Seams")}
  </div></body></html>`;
}

function turnaroundSheetHtml(gender, num, title, subtitle, metrics) {
  const isF = gender === "female";
  const P = isF ? "F" : "M";
  const px = isF ? "f" : "m";
  const hairName = isF ? "Hair_Long" : "Hair_SimpleParted";
  const pw = 508, ph = 1044;

  const panels = [
    buildPanelHtml({
      imgName: `${gender}_front.png`,
      badge: "FRONT (−Y / +Z THREE.JS)",
      panelW: pw, panelH: ph, rawW: 840, rawH: 1120,
      anchorKey: `${gender}_front`,
      callouts: [
        { code: `${P}1`, name: `char_${px}_hair`, label: `Tóc modular (${hairName})`, anchor: "hair_crown", side: "left", y: 0.25, kind: "hair" },
        { code: `${P}3`, name: `char_${px}_body`, label: "Mặt trẻ trung + lông mày liền", anchor: "ears", side: "right", y: 0.30, kind: "skin" },
        { code: `${P}5`, name: `char_${px}_collar`, label: "Cổ bẻ mỏng 2.8mm ôm sát", anchor: "collar", side: "left", y: 0.36, kind: "accent" },
        { code: `${P}7`, name: "sleeve_cuffs", label: "Viền tay ngắn cắt phẳng", anchor: "sleeves", side: "right", y: 0.41, kind: "accent" },
        { code: `${P}6`, name: "shirt_on_model", label: "Áo polo phẳng + logo thật", anchor: "shirt", side: "left", y: 0.49, kind: "top" },
        { code: `${P}H`, name: `char_${px}_body (hand)`, label: "Bàn tay 5 ngón gốc", anchor: "hand", side: "right", y: 0.54, kind: "skin" },
        { code: `${P}8`, name: "pants_on_model", label: "Quần suông xanh than", anchor: "pants", side: "left", y: 0.61, kind: "bot" },
        { code: `${P}9`, name: `char_${px}_shoes`, label: "Giày thể thao dây 3D", anchor: "shoes", side: "right", y: 0.80, kind: "shoes" },
      ],
    }),
    buildPanelHtml({
      imgName: `${gender}_three_quarter.png`,
      badge: "THREE-QUARTER (3/4 FRONT)",
      panelW: pw, panelH: ph, rawW: 840, rawH: 1120,
      anchorKey: `${gender}_three_quarter`,
      callouts: [
        { code: `${P}4`, name: `char_${px}_eyes`, label: "Mắt 3D gốc tròn mượt", anchor: "eyes", side: "right", y: 0.30, kind: "eye" },
        { code: `${P}-U2`, name: "stripe_navy_right", label: "5 sọc chéo xanh than", anchor: "stripe_navy_right", side: "left", y: 0.45, kind: "top" },
        { code: `${P}-U3`, name: "logo_vnu.png", label: "Logo VNU-HCM thật", anchor: "logo_vnuhcm", side: "right", y: 0.47, kind: "top" },
        { code: `${P}-L1`, name: "pants_stripe", label: "Sọc dọc xanh–trắng", anchor: "pants_stripe", side: "left", y: 0.72, kind: "bot" },
        { code: `${P}-L3`, name: "shoe_midsole", label: "Đế cao su Z = 0", anchor: "shoe_midsole", side: "right", y: 0.82, kind: "shoes" },
      ],
    }),
    buildPanelHtml({
      imgName: `${gender}_side.png`,
      badge: "SIDE PROFILE (90°)",
      panelW: pw, panelH: ph, rawW: 840, rawH: 1120,
      anchorKey: `${gender}_side`,
      callouts: [
        { code: `${P}1`, name: `char_${px}_hair`, label: "Khối tóc ôm gáy mượt", anchor: "hair_crown", side: "right", y: 0.25, kind: "hair" },
        { code: `${P}-F5`, name: "nose_tip", label: "Mũi & môi stylized gốc", anchor: "nose_tip", side: "left", y: 0.32, kind: "skin" },
        { code: `${P}-L1`, name: "pants_stripe", label: "Sọc dọc thẳng ống chân", anchor: "pants_stripe", side: "right", y: 0.73, kind: "bot" },
        { code: `${P}9`, name: `char_${px}_shoes`, label: "Form giày chạy bộ", anchor: "shoes", side: "left", y: 0.82, kind: "shoes" },
      ],
    }),
    buildPanelHtml({
      imgName: `${gender}_back.png`,
      badge: "BACK (+Y / −Z THREE.JS)",
      panelW: pw, panelH: ph, rawW: 840, rawH: 1120,
      anchorKey: `${gender}_back`,
      callouts: [
        { code: `${P}5`, name: `char_${px}_collar`, label: "Cổ bẻ sau gáy liền mạch", anchor: "collar", side: "left", y: 0.37, kind: "accent" },
        { code: `${P}10`, name: "back_print_vnuhcm", label: "Chữ in ĐHQG TP.HCM", anchor: "back_print_vnuhcm", side: "right", y: 0.45, kind: "top" },
        { code: `${P}H`, name: `char_${px}_body (hand)`, label: "Tư thế thả lỏng gốc", anchor: "hand", side: "right", y: 0.54, kind: "skin" },
        { code: `${P}8`, name: "pants_on_model", label: "Dáng quần suông sau", anchor: "pants", side: "left", y: 0.61, kind: "bot" },
      ],
    }),
  ];

  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>${BASE_CSS}
    html,body{width:2160px;height:1260px;}
    .row{display:flex;gap:18px;flex:1;align-items:center;}
  </style></head><body><div class="sheet">
    <div class="header">
      <div>
        <div class="kicker">Character Design Sheet ${num} / 05 — ${gender.toUpperCase()} Turnaround (v9 Redesign)</div>
        <div class="title">${title}</div>
        <div class="subtitle">${subtitle}</div>
      </div>
      <div class="pills">
        <span class="pill">${metrics.height_m.toFixed(2)} m • ${metrics.tris.toLocaleString("en-US")} tris</span>
        <span class="pill dark">${metrics.glb_mb.toFixed(3)} MB GLB</span>
      </div>
    </div>
    <div class="row">${panels.join("")}</div>
    ${buildFooter("v9 Redesign • Human Base v1.4.1 • Integrated Brows • Sleek 2.8mm Collar • Bisected Seams")}
  </div></body></html>`;
}

function closeupsSheetHtml(gender, num, title, subtitle) {
  const isF = gender === "female";
  const P = isF ? "F" : "M";
  const px = isF ? "f" : "m";
  const hairName = isF ? "Hair_Long" : "Hair_SimpleParted";
  const pw = 608, ph = 860;

  const panels = [
    buildPanelHtml({
      imgName: `${gender}_closeup_head.png`,
      badge: "CẬN CẢNH ĐẦU & KHUÔN MẶT (EYE-LEVEL 3/4)",
      panelW: pw, panelH: ph, rawW: 900, rawH: 900,
      anchorKey: `${gender}_closeup_head`,
      callouts: [
        { code: `${P}1`, name: `char_${px}_hair`, label: `Tóc ${hairName} dịu mượt`, anchor: "hair_crown", side: "left", y: 0.30, kind: "hair" },
        { code: `${P}2`, name: "eyebrows", label: "Lông mày vẽ liền trên da", anchor: "eyebrows", side: "left", y: 0.39, kind: "skin" },
        { code: `${P}4`, name: `char_${px}_eyes`, label: "Mắt 3D gốc tròn mượt", anchor: "eyes", side: "right", y: 0.45, kind: "eye" },
        { code: `${P}-E`, name: "ears", label: "Tai thu gọn hài hòa", anchor: "ears", side: "left", y: 0.48, kind: "skin" },
        { code: `${P}-N`, name: "nose_tip", label: "Mũi stylized tinh chỉnh", anchor: "nose_tip", side: "right", y: 0.53, kind: "skin" },
        { code: `${P}-M`, name: "mouth_smile", label: "Môi hồng tự nhiên", anchor: "mouth_smile", side: "right", y: 0.60, kind: "skin" },
      ],
    }),
    buildPanelHtml({
      imgName: `${gender}_closeup_upper.png`,
      badge: "CẬN CẢNH ÁO POLO, LOGO THẬT & CỔ BẺ",
      panelW: pw, panelH: ph, rawW: 900, rawH: 900,
      anchorKey: `${gender}_closeup_upper`,
      callouts: [
        { code: `${P}5`, name: `char_${px}_collar`, label: "Cổ bẻ mỏng + trụ & 2 khuy", anchor: "collar", side: "left", y: 0.22, kind: "accent" },
        { code: `${P}-U2`, name: "stripe_navy_right", label: "5 sọc chéo xanh than", anchor: "stripe_navy_right", side: "left", y: 0.42, kind: "top" },
        { code: `${P}-U3`, name: "logo_vnu.png", label: "Logo VNU-HCM thật sắc nét", anchor: "logo_vnuhcm", side: "right", y: 0.45, kind: "top" },
        { code: `${P}-U4`, name: "stripe_sky_left", label: "Sọc chéo xanh da trời", anchor: "stripe_sky_left", side: "right", y: 0.60, kind: "top" },
      ],
    }),
    buildPanelHtml({
      imgName: `${gender}_closeup_lower.png`,
      badge: "CẬN CẢNH QUẦN SUÔNG & GIÀY DÂY 3D",
      panelW: pw, panelH: ph, rawW: 900, rawH: 900,
      anchorKey: `${gender}_closeup_lower`,
      callouts: [
        { code: `${P}8`, name: "pants_on_model", label: "Quần suông dáng thể thao", anchor: "pants", side: "left", y: 0.28, kind: "bot" },
        { code: `${P}-L1`, name: "pants_stripe", label: "Sọc dọc xanh–trắng", anchor: "pants_stripe", side: "left", y: 0.56, kind: "bot" },
        { code: `${P}9`, name: `char_${px}_shoes`, label: "Thân giày + dây 3D", anchor: "shoes", side: "right", y: 0.72, kind: "shoes" },
        { code: `${P}-L3`, name: "shoe_midsole", label: "Đế cao su dày (Z = 0)", anchor: "shoe_midsole", side: "right", y: 0.80, kind: "shoes" },
      ],
    }),
  ];

  return `<!DOCTYPE html><html><head><meta charset="utf-8"><style>${BASE_CSS}
    html,body{width:1920px;height:1080px;}
    .row{display:flex;gap:20px;flex:1;align-items:center;}
  </style></head><body><div class="sheet">
    <div class="header">
      <div>
        <div class="kicker">Character Design Sheet ${num} / 05 — ${gender.toUpperCase()} Close-ups (v9)</div>
        <div class="title">${title}</div>
        <div class="subtitle">${subtitle}</div>
      </div>
      <div class="pills">
        <span class="pill">Tóc: ${hairName}</span>
        <span class="pill dark">Shape Keys: blink, smile (= 0.0)</span>
      </div>
    </div>
    <div class="row">${panels.join("")}</div>
    ${buildFooter("v9 Redesign • Human Base v1.4.1 • Integrated Brows • Sleek 2.8mm Collar • Bisected Seams")}
  </div></body></html>`;
}

async function main() {
  const browser = await chromium.launch({
    executablePath: CHROME_PATH,
    headless: true,
    args: ["--no-sandbox", "--disable-gpu"],
  });
  const jobs = [
    { name: "sheet_01_overview_comparison.png", w: 1920, h: 1120, html: sheet01Html() },
    {
      name: "sheet_02_male_turnaround_annotated.png", w: 2160, h: 1260,
      html: turnaroundSheetHtml("male", "02", "Nhân vật Nam — Góc quay 360° (char_student_male)", "Dáng stylized v1.4.1 • Lông mày liền mạch • Cổ bẻ mỏng 2.8mm • Quần suông xanh than", audit.male),
    },
    {
      name: "sheet_03_male_closeups_annotated.png", w: 1920, h: 1080,
      html: closeupsSheetHtml("male", "03", "Chi tiết Cận cảnh — Nhân vật Nam (char_student_male)", "Soi kỹ mặt sạch không xếp lớp, mắt 3D gốc tròn mượt, cổ bẻ ôm sát, logo VNU thật và giày thể thao"),
    },
    {
      name: "sheet_04_female_turnaround_annotated.png", w: 2160, h: 1260,
      html: turnaroundSheetHtml("female", "04", "Nhân vật Nữ — Góc quay 360° (char_student_female)", "Dáng stylized v1.4.1 • Lông mày liền mạch • Cổ bẻ mỏng 2.8mm • Quần suông xanh than giống nam", audit.female),
    },
    {
      name: "sheet_05_female_closeups_annotated.png", w: 1920, h: 1080,
      html: closeupsSheetHtml("female", "05", "Chi tiết Cận cảnh — Nhân vật Nữ (char_student_female)", "Soi kỹ mặt sạch không xếp lớp, mắt 3D gốc tròn mượt, cổ bẻ ôm sát, logo VNU thật và giày thể thao"),
    },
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

