/**
 * Composes TWO face verification sheets via playwright-core + Chrome:
 *   1. previews/hairs/sheet_hairless_bases.png     (updated 5-angle hairless sheet)
 *   2. previews/hairs/sheet_face_refinement_v2.png (close-ups with pins 1-4 + Duo M1/F1)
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
const FIT = JSON.parse(fs.readFileSync(path.join(__dirname, "cranium_fit.json"), "utf8"));
const CHROME_PATH = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";

function imgUri(name) {
  return "data:image/png;base64," + fs.readFileSync(path.join(RAW_DIR, name)).toString("base64");
}

function overlaySvg(pins) {
  const palette = { 1: "#DB2777", 2: "#2563EB", 3: "#059669", 4: "#D97706" };
  const els = pins
    .map(
      (p) => `
      <line x1="${p.tx}" y1="${p.ty}" x2="${p.lx}" y2="${p.ly}" stroke="rgba(255,255,255,0.92)" stroke-width="1.9" />
      <line x1="${p.tx}" y1="${p.ty}" x2="${p.lx}" y2="${p.ly}" stroke="${palette[p.n]}" stroke-width="1.0" />
      <circle cx="${p.tx}" cy="${p.ty}" r="2.2" fill="${palette[p.n]}" stroke="#FFF" stroke-width="1.0" />
      <circle cx="${p.lx}" cy="${p.ly}" r="5.6" fill="${palette[p.n]}" stroke="#FFF" stroke-width="1.3" />
      <text x="${p.lx}" y="${p.ly + 2.3}" text-anchor="middle" fill="#FFF" font-family="Segoe UI, Arial, sans-serif" font-size="6.4" font-weight="800">${p.n}</text>`
    )
    .join("");
  return `<svg class="ov" viewBox="0 0 100 100" preserveAspectRatio="none">${els}</svg>`;
}

function hairlessSheetHtml() {
  const views = [
    ["front", "FRONT (-Y)"],
    ["three_quarter", "3/4 FRONT"],
    ["side", "SIDE (90°)"],
    ["back", "BACK (+Y)"],
    ["top", "TOP-DOWN (+Z)"],
  ];
  const row = (gender, badge, title) => {
    const f = FIT[gender];
    const cells = views
      .map(
        ([k, lbl]) => `
        <div class="cell"><span class="tag">${lbl}</span><img src="${imgUri(`hairless_${gender}_${k}.png`)}" /></div>`
      )
      .join("");
    return `
      <div class="row-card">
        <div class="row-head">
          <div class="row-left">
            <span class="badge ${gender}">${badge}</span>
            <span class="row-title">${title}</span>
          </div>
          <div class="row-stats">
            R=(${f.radii.map((x) => x.toFixed(3)).join(", ")}) m · Socket=(${f.center.map((x) => x.toFixed(3)).join(", ")}) ·
            Scale=(${f.socket_scale.map((x) => x.toFixed(3)).join(", ")}) · <b>${f.tris.toLocaleString()}</b> tris · ${f.glb_mb} MB · Open scalp: <b>${f.open_scalp_edges}</b>
          </div>
        </div>
        <div class="grid5">${cells}</div>
      </div>`;
  };

  return `<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8" /><style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    html, body { width: 1920px; height: 1120px; font-family: "Segoe UI", Arial, sans-serif; background: #F1F5FA; color: #162542; overflow: hidden; }
    .sheet { padding: 22px 26px; display: flex; flex-direction: column; height: 100%; }
    .hdr { display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 2px solid #D5E0EE; padding-bottom: 10px; margin-bottom: 14px; }
    .kicker { font-size: 11px; font-weight: 800; letter-spacing: 0.1em; color: #2B74C7; text-transform: uppercase; }
    h1 { font-size: 25px; font-weight: 800; color: #12213D; margin-top: 2px; }
    .sub { font-size: 12.5px; color: #4E6080; margin-top: 2px; }
    .pills { display: flex; gap: 8px; }
    .pill { font-size: 11px; font-weight: 700; padding: 5px 12px; border-radius: 999px; background: #E6EFFC; color: #1B55A3; border: 1px solid #C5DAF7; }
    .pill.dark { background: #162542; color: #FFF; border-color: #162542; }
    .row-card { background: #FFF; border: 1px solid #D5E0EE; border-radius: 14px; padding: 12px; margin-bottom: 14px; flex: 1; display: flex; flex-direction: column; }
    .row-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
    .row-left { display: flex; align-items: center; gap: 10px; }
    .badge { color: #FFF; font-size: 11px; font-weight: 800; padding: 3px 10px; border-radius: 999px; }
    .badge.male { background: #1D5FB8; } .badge.female { background: #B83A6F; }
    .row-title { font-size: 14px; font-weight: 700; color: #12213D; }
    .row-stats { font-size: 11.5px; color: #4E6080; }
    .grid5 { display: grid; grid-template-columns: repeat(5, 1fr); gap: 10px; flex: 1; min-height: 0; }
    .cell { position: relative; border-radius: 10px; overflow: hidden; border: 1px solid #C3D0E2; background: #B8C2D0; }
    .cell img { width: 100%; height: 100%; object-fit: cover; display: block; }
    .tag { position: absolute; top: 7px; left: 7px; background: rgba(18,29,49,.8); color: #FFF; font-size: 9.5px; font-weight: 700; padding: 3px 7px; border-radius: 5px; }
    .ftr { display: flex; justify-content: space-between; font-size: 11px; color: #566A8B; padding-top: 6px; border-top: 1px solid #D5E0EE; }
  </style></head><body><div class="sheet">
    <div class="hdr">
      <div>
        <div class="kicker">USSH Virtual Sports Arena · Character Base Sheet v3 (Authentic human-base Restore)</div>
        <h1>2 Nhân Vật Gốc Không Tóc — Khôi Phục Khối Mặt Tròn Mịn Bầu Bĩnh Từ human-base-meshes</h1>
        <div class="sub">Nam: GEO-head_stylized · Nữ: GEO-body_female_stylized · Bảo toàn _v1.blend gốc, 4 shape keys &amp; node hair_socket</div>
      </div>
      <div class="pills"><span class="pill">FILE GỐC _v1.blend: KHÔNG ĐỤNG</span><span class="pill dark">0 OPEN SCALP EDGES</span></div>
    </div>
    ${row("male", "♂ NAM (GEO-head_stylized)", "char_student_male_hairless (.blend / .glb)")}
    ${row("female", "♀ NỮ (GEO-body_female_stylized)", "char_student_female_hairless (.blend / .glb)")}
    <div class="ftr"><span>assets-src/blender/character_pipeline/build_hairless_bases.py</span><span>Authentic human-base-meshes-bundle-v1.4.1 BVH Surface Restore</span></div>
  </div></body></html>`;
}

function faceRefinementHtml() {
  const malePins = {
    front: [
      { n: 2, tx: 50, ty: 51, lx: 16, ly: 46 },
      { n: 1, tx: 50, ty: 61, lx: 84, ly: 58 },
      { n: 3, tx: 37, ty: 56, lx: 16, ly: 66 },
      { n: 4, tx: 50, ty: 74, lx: 84, ly: 76 },
    ],
    q34: [
      { n: 2, tx: 35, ty: 51, lx: 14, ly: 46 },
      { n: 1, tx: 39, ty: 62, lx: 14, ly: 68 },
      { n: 3, tx: 57, ty: 56, lx: 85, ly: 54 },
      { n: 4, tx: 46, ty: 74, lx: 85, ly: 76 },
    ],
    side: [
      { n: 2, tx: 30, ty: 50, lx: 13, ly: 40 },
      { n: 1, tx: 35, ty: 61, lx: 13, ly: 60 },
      { n: 4, tx: 39, ty: 73, lx: 15, ly: 78 },
    ],
  };
  const femalePins = {
    front: [
      { n: 3, tx: 35, ty: 56, lx: 15, ly: 52 },
      { n: 1, tx: 50, ty: 62, lx: 84, ly: 58 },
      { n: 4, tx: 40, ty: 72, lx: 15, ly: 74 },
    ],
    q34: [
      { n: 1, tx: 40, ty: 62, lx: 14, ly: 64 },
      { n: 3, tx: 57, ty: 58, lx: 85, ly: 54 },
      { n: 4, tx: 48, ty: 74, lx: 85, ly: 76 },
    ],
    side: [
      { n: 2, tx: 31, ty: 51, lx: 13, ly: 40 },
      { n: 1, tx: 35, ty: 62, lx: 13, ly: 60 },
      { n: 4, tx: 39, ty: 74, lx: 15, ly: 78 },
    ],
  };

  const makeCells = (gender, pinSet) =>
    [
      ["front", "CLOSE-UP FRONT"],
      ["q34", "CLOSE-UP 3/4"],
      ["side", "PROFILE SIDE (90°)"],
    ]
      .map(
        ([k, lbl]) => `
      <div class="cell">
        <span class="tag">${lbl}</span>
        <img src="${imgUri(`face_${gender}_${k}.png`)}" />
        ${overlaySvg(pinSet[k])}
      </div>`
      )
      .join("");

  return `<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8" /><style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    html, body { width: 1920px; height: 1460px; font-family: "Segoe UI", Arial, sans-serif; background: #F1F5FA; color: #162542; overflow: hidden; }
    .sheet { padding: 22px 26px; display: flex; flex-direction: column; height: 100%; }
    .hdr { display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 2px solid #D5E0EE; padding-bottom: 10px; margin-bottom: 10px; }
    .kicker { font-size: 11px; font-weight: 800; letter-spacing: 0.1em; color: #2B74C7; text-transform: uppercase; }
    h1 { font-size: 25px; font-weight: 800; color: #12213D; margin-top: 2px; }
    .sub { font-size: 12.5px; color: #4E6080; margin-top: 2px; }
    .legend { display: flex; justify-content: space-between; align-items: center; background: #FFF; border: 1px solid #D5E0EE; border-radius: 10px; padding: 8px 14px; margin-bottom: 12px; font-size: 11.8px; }
    .leg-l { display: flex; gap: 18px; }
    .leg { display: flex; align-items: center; gap: 6px; font-weight: 600; }
    .dot { display: inline-flex; align-items: center; justify-content: center; width: 20px; height: 20px; border-radius: 999px; color: #FFF; font-weight: 800; font-size: 11px; }
    .row { display: grid; grid-template-columns: 280px 1fr; gap: 12px; background: #FFF; border: 1px solid #D5E0EE; border-radius: 14px; padding: 12px; margin-bottom: 12px; height: 420px; overflow: hidden; }
    .info { display: flex; flex-direction: column; justify-content: center; padding: 8px 12px 8px 6px; border-right: 1px solid #E5ECF5; }
    .badge { display: inline-block; width: fit-content; color: #FFF; font-size: 11px; font-weight: 800; padding: 3px 10px; border-radius: 999px; margin-bottom: 8px; }
    .badge.male { background: #1D5FB8; } .badge.female { background: #B83A6F; }
    .info h2 { font-size: 17px; font-weight: 800; color: #12213D; margin-bottom: 8px; }
    .info ul { list-style: none; font-size: 12px; color: #425577; line-height: 1.65; }
    .info li b { color: #162542; }
    .grid3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; height: 100%; min-height: 0; }
    .duo-row { display: grid; grid-template-columns: 280px 1fr 1fr; gap: 12px; background: #FFF; border: 1px solid #D5E0EE; border-radius: 14px; padding: 12px; flex: 1; min-height: 0; overflow: hidden; }
    .cell { position: relative; border-radius: 10px; overflow: hidden; border: 1px solid #C0CDE0; background: #A8B2C0; min-height: 0; }
    .cell img { width: 100%; height: 100%; object-fit: cover; object-position: center; display: block; }
    .ov { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; }
    .tag { position: absolute; top: 7px; left: 7px; z-index: 2; background: rgba(18,29,49,.82); color: #FFF; font-size: 9.5px; font-weight: 700; padding: 3px 7px; border-radius: 5px; }
    .ftr { display: flex; justify-content: space-between; font-size: 11px; color: #566A8B; margin-top: 8px; padding-top: 6px; border-top: 1px solid #D5E0EE; }
  </style></head><body><div class="sheet">
    <div class="hdr">
      <div>
        <div class="kicker">USSH Virtual Sports Arena · Authentic human-base Face Restore (v3)</div>
        <h1>Cận Cảnh Gương Mặt Bầu Bĩnh, Tròn Mịn (Khôi Phục Từ human-base-meshes-bundle-v1.4.1)</h1>
        <div class="sub">Bỏ hoàn toàn gọt má/bóp hàm thủ công · Dựng thẳng theo khối gốc GEO-head_stylized (Nam) &amp; GEO-body_female_stylized (Nữ)</div>
      </div>
    </div>
    <div class="legend">
      <div class="leg-l">
        <span class="leg"><span class="dot" style="background:#DB2777">1</span> Môi / Khóe cười (thu vào, cười mỉm tự nhiên)</span>
        <span class="leg"><span class="dot" style="background:#2563EB">2</span> Mũi (thu gọn cánh &amp; đầu mũi nam)</span>
        <span class="leg"><span class="dot" style="background:#059669">3</span> Má &amp; Gò má (hết phình tròn)</span>
        <span class="leg"><span class="dot" style="background:#D97706">4</span> Viền hàm &amp; Cằm (thanh thoát, mềm mịn)</span>
      </div>
      <span style="color:#4E6080;">Gọi tên chỉnh sửa: <b>"Nam-1 / Nữ-3 / Nam-2..."</b></span>
    </div>
    <div class="row">
      <div class="info">
        <span class="badge male">♂ NAM v3</span>
        <h2>GEO-head_stylized</h2>
        <ul>
          <li><b>Khối mặt gốc:</b> tròn mịn, bầu bĩnh trẻ trung (eye→chin/ew = 0.900)</li>
          <li><b>1. Môi:</b> gọn tự nhiên theo khối chuẩn, cười mỉm 0.52</li>
          <li><b>2. Mũi:</b> giữ nguyên dáng stylized bo tròn mềm mại</li>
          <li><b>3. Má &amp; 4. Hàm:</b> KHÔNG gọt má hay bóp hàm</li>
        </ul>
      </div>
      <div class="grid3">${makeCells("male", malePins)}</div>
    </div>
    <div class="row">
      <div class="info">
        <span class="badge female">♀ NỮ v3</span>
        <h2>GEO-body_female_stylized</h2>
        <ul>
          <li><b>Khối mặt gốc:</b> bầu bĩnh đáng yêu (eye→chin/ew = 0.757)</li>
          <li><b>1. Môi:</b> tự nhiên, không nhô, cười mỉm 0.58</li>
          <li><b>3. Má:</b> phúng phính tròn mịn đúng chuẩn bundle gốc</li>
          <li><b>4. Viền hàm:</b> bo tròn mềm mại, hết hẳn gầy gò</li>
        </ul>
      </div>
      <div class="grid3">${makeCells("female", femalePins)}</div>
    </div>
    <div class="duo-row">
      <div class="info">
        <span class="badge" style="background:#1E355E">DUO + HAIR v3.3</span>
        <h2>Gắn Thử Tóc M1 &amp; F1</h2>
        <ul>
          <li><b>Nam:</b> hair_m01_swept_side_layer</li>
          <li><b>Nữ:</b> hair_f01_side_tucked_silky (kẹp navy)</li>
          <li>Kiểm chứng tương thích <b>hair_socket</b> sau khi sửa mặt</li>
        </ul>
      </div>
      <div class="cell"><span class="tag">DUO FRONT (M1 + F1)</span><img src="${imgUri("duo_with_hair_front.png")}" /></div>
      <div class="cell"><span class="tag">DUO 3/4 (M1 + F1)</span><img src="${imgUri("duo_with_hair_q34.png")}" /></div>
    </div>
    <div class="ftr"><span>Blender 5.3 Cycles AgX · 640px / 28 samples · POSE mode</span><span>Non-destructive from _v1.blend · 0 open scalp edges</span></div>
  </div></body></html>`;
}

async function main() {
  const browser = await chromium.launch({
    executablePath: CHROME_PATH,
    headless: true,
    args: ["--no-sandbox", "--disable-gpu-sandbox"],
  });
  for (const [name, w, h, html] of [
    ["sheet_hairless_bases.png", 1920, 1120, hairlessSheetHtml()],
    ["sheet_face_refinement_v2.png", 1920, 1460, faceRefinementHtml()],
  ]) {
    const page = await browser.newPage({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
    await page.setContent(html, { waitUntil: "load" });
    const out = path.join(PREV_DIR, name);
    await page.screenshot({ path: out, type: "png" });
    await page.close();
    console.log(`Wrote ${out} (${Math.round(fs.statSync(out).size / 1024)} KB)`);
  }
  await browser.close();
}

main();
