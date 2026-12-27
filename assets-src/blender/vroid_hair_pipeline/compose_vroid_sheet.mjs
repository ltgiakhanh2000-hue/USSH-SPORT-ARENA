/**
 * Composes annotated contact sheet previews/sheet_vroid_hairs.png from vroid_hairs_meta.json.
 * Uses playwright-core + local Chrome (matches the rest of USSH's QA sheets).
 */

import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright-core");

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PREV_DIR = path.join(__dirname, "previews");
const META_PATH = path.join(PREV_DIR, "vroid_hairs_meta.json");
const CHROME_PATH = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe";

if (!fs.existsSync(META_PATH)) {
  console.error(`Missing ${META_PATH}. Run fit_vroid_hair.py --final first.`);
  process.exit(1);
}

const meta = JSON.parse(fs.readFileSync(META_PATH, "utf8")).filter((m) =>
  fs.existsSync(path.join(PREV_DIR, `${m.slug}_front.png`))
);
if (!meta.length) {
  console.error("No rendered VRoid preview PNGs found.");
  process.exit(1);
}

const imgUri = (name) => {
  const fp = path.join(PREV_DIR, name);
  if (!fs.existsSync(fp)) return "";
  return "data:image/png;base64," + fs.readFileSync(fp).toString("base64");
};

const VIEWS = [
  { key: "front", label: "FRONT" },
  { key: "q34", label: "3/4 VIEW" },
  { key: "side", label: "SIDE (90°)" },
  { key: "back", label: "BACK" },
  { key: "cavity", label: "CAVITY" },
];

const rowsHtml = meta
  .map((item) => {
    const color = item.gender === "male" ? "#1D5FB8" : "#B83A6F";
    const cells = VIEWS.map((v) => {
      const src = imgUri(`${item.slug}_${v.key}.png`);
      return `<div class="cell"><span class="tag">${v.label}</span>${
        src ? `<img src="${src}" />` : `<span style="color:#E5ECF5;font-size:11px">fast mode</span>`
      }</div>`;
    }).join("");
    return `
      <div class="row">
        <div class="info">
          <div class="code-line"><span class="code" style="background:${color}">${item.code}</span><span class="gender">${item.gender === "male" ? "NAM" : "NỮ"}</span></div>
          <div class="name">${item.label}</div>
          <div class="slug">${item.slug}.glb</div>
          <div class="stats">
            <div><b>${item.tris.toLocaleString()}</b> tris · <b>${item.glb_kb}</b> KB</div>
            <div>Source: <b>${item.vrm}</b></div>
            <div>Mats: <b>${(item.materials || []).join(", ")}</b></div>
            <div>Mode: <b>${item.mode}</b> · ${item.sec}s</div>
          </div>
        </div>
        <div class="grid">${cells}</div>
      </div>`;
  })
  .join("");

const height = 160 + meta.length * 320;
const html = `<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8" /><style>
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1920px;height:${height}px;font-family:"Segoe UI",Arial,sans-serif;background:#F4F7FB;color:#1A2B4C;overflow:hidden}
.sheet{display:flex;flex-direction:column;width:100%;height:100%;padding:22px 28px 16px}
.header{display:flex;justify-content:space-between;align-items:flex-end;border-bottom:2px solid #DCE4F0;padding-bottom:10px;margin-bottom:14px}
.kicker{font-size:11px;font-weight:800;letter-spacing:.1em;color:#2B74C7;text-transform:uppercase}
.title{font-size:25px;font-weight:800;color:#152544}
.sub{font-size:12px;color:#526485;margin-top:2px}
.pill{font-size:11px;font-weight:700;padding:6px 12px;border-radius:999px;background:#1A2B4C;color:#F5F7FA}
.rows{display:flex;flex-direction:column;gap:14px}
.row{display:grid;grid-template-columns:265px 1fr;gap:14px;background:#FFF;border:1px solid #D7E0EE;border-radius:14px;padding:12px;height:300px}
.info{display:flex;flex-direction:column;justify-content:center;padding:6px 10px;border-right:1px solid #E5ECF5}
.code-line{display:flex;align-items:center;gap:8px;margin-bottom:8px}
.code{color:#FFF;font-weight:800;font-size:12px;padding:3px 9px;border-radius:6px}
.gender{font-size:11px;font-weight:800;color:#5A6B89}
.name{font-size:14.5px;font-weight:700;margin-bottom:4px}
.slug{font-size:11px;font-family:Consolas,monospace;color:#2B74C7;margin-bottom:10px}
.stats{font-size:11.5px;color:#4A5B7A;line-height:1.65}.stats b{color:#1A2B4C}
.grid{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;height:100%}
.cell{position:relative;background:#7A8596;border-radius:10px;overflow:hidden;border:1px solid #BAC6D6;display:flex;align-items:center;justify-content:center}
.cell img{width:100%;height:100%;object-fit:cover;display:block}
.tag{position:absolute;top:7px;left:7px;background:rgba(20,32,54,.78);color:#F4F7FB;font-size:9.5px;font-weight:700;padding:3px 7px;border-radius:5px}
</style></head><body><div class="sheet">
<div class="header"><div>
<div class="kicker">USSH Virtual Sports Arena · VRoid Studio → Blender Auto-Fit PBR</div>
<div class="title">Kiểm Chứng Tóc VRoid Đã Khớp Sọ hair_socket (POSE mode)</div>
<div class="sub">Auto-isolate Hair · BVH clearance push-out · Hollow Scalp Cap · MToon → Principled BSDF PBR</div>
</div><span class="pill">${meta.length} Styles</span></div>
<div class="rows">${rowsHtml}</div></div></body></html>`;

const browser = await chromium.launch({
  executablePath: CHROME_PATH,
  headless: true,
  args: ["--no-sandbox", "--disable-gpu-sandbox"],
});
const page = await browser.newPage({ viewport: { width: 1920, height }, deviceScaleFactor: 1 });
await page.setContent(html, { waitUntil: "load" });
const outPath = path.join(PREV_DIR, "sheet_vroid_hairs.png");
await page.screenshot({ path: outPath });
await browser.close();
console.log(`Wrote ${outPath} (${Math.round(fs.statSync(outPath).size / 1024)} KB)`);
