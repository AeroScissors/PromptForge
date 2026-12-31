#!/usr/bin/env node
// Real-browser validation of preview pages with Playwright (Phase 2.1.1). Original kit environment:
// it has the playwright package but no browser binary, and browser downloads are blocked. jsdom checks
// (preview_runtime_check.js) are NOT real-browser verification and are never reported as such.
//
// Setup on a machine with a browser (nothing global; see evals/native/BROWSER_TEST.md):
//   mkdir pf-browser && cd pf-browser && npm init -y && npm install playwright@1.63.0
//   npx playwright install chromium
//   NODE_PATH=$PWD/node_modules node <repo>/evals/tools/preview_browser_check.mjs \
//       --templates <repo>/technical-prompt/assets --summary results.json --out shots  page1.html page2.html
//
// Arguments
//   page.html            a preview to check; its kind (ui, game, storyboard, diagram) is detected from
//                        the template it was built from; force one with page.html=kind
//   --templates DIR      also open every template in DIR with no content (missing-content recovery)
//   --out DIR            screenshots per page and viewport
//   --summary FILE       one JSON file with every result and an overall verdict
//   --browser NAME       chromium (default), firefox or webkit
//
// Each page is checked at a narrow (360x740) and a desktop (1280x800) viewport, offline: the context is
// set offline and every request that is not file:, data:, blob: or about: is aborted and recorded.
// Checks: uncaught errors and console errors (load and every interaction), horizontal scroll, visible
// elements overflowing the viewport (outside scroll containers), visible text, buttons under 24x24 px
// (reported, not failed), and per kind:
//   storyboard  Play changes the frame; frame and shot steps run; the contact sheet opens
//   game        the main canvas has varied pixels; it changes over time; Pause stops it; Restart runs
//               without errors and the canvas is drawn again
//   ui          Compare toggles; Reload brings the frame back to its first state (pixel comparison)
//   diagram     an SVG with nodes is drawn
// Exit codes: 0 all passed, 1 a check failed, 2 no browser could be started (runtime rendering PENDING).
import { createRequire } from "module";
import fs from "fs";
import path from "path";
import { pathToFileURL } from "url";

const require = createRequire(import.meta.url);
let pw;
try {
  pw = require("playwright");
} catch {
  console.error("playwright is not installed; see the header of this file");
  process.exit(2);
}

const VIEWPORTS = [
  { name: "narrow", width: 360, height: 740 },
  { name: "desktop", width: 1280, height: 800 },
];
const args = process.argv.slice(2);
let outDir = null, summaryFile = null, templatesDir = null, browserName = "chromium";
const pages = [];
for (let i = 0; i < args.length; i++) {
  if (args[i] === "--out") outDir = args[++i];
  else if (args[i] === "--summary") summaryFile = args[++i];
  else if (args[i] === "--templates") templatesDir = args[++i];
  else if (args[i] === "--browser") browserName = args[++i];
  else {
    const [file, kind] = args[i].split("=");
    pages.push({ file, kind: kind || null, mode: "preview" });
  }
}
if (templatesDir) {
  for (const f of fs.readdirSync(templatesDir).filter((f) => f.endsWith(".html")).sort())
    pages.push({ file: path.join(templatesDir, f), kind: null, mode: "template-without-content" });
}
if (!pages.length) {
  console.error("usage: preview_browser_check.mjs [--templates DIR] [--out DIR] [--summary FILE] page.html[=kind] ...");
  process.exit(2);
}
if (outDir) fs.mkdirSync(outDir, { recursive: true });

export function detectKind(html) {
  if (/<canvas id="game"/.test(html)) return "game";
  if (/id="contact"/.test(html) && /id="seek"/.test(html)) return "storyboard";
  if (/id="reload"/.test(html) && /id="compare"/.test(html)) return "ui";
  if (/<title>Diagram preview<\/title>/.test(html) || /No diagram found/.test(html)) return "diagram";
  return "unknown";
}

const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const same = (a, b) => !!(a && b && a.equals(b));

async function layout(page) {
  return page.evaluate(() => {
    const vw = window.innerWidth;
    const insideScroller = (el) => {
      for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
        const s = getComputedStyle(p);
        if (/(auto|scroll|hidden|clip)/.test(s.overflowX + " " + s.overflow)) return true;
      }
      return false;
    };
    const over = [];
    for (const el of document.body.querySelectorAll("*")) {
      const r = el.getBoundingClientRect();
      const s = getComputedStyle(el);
      if (!r.width || !r.height || s.visibility === "hidden" || s.display === "none" || s.position === "fixed") continue;
      if ((r.right > vw + 1 || r.left < -1) && !insideScroller(el))
        over.push((el.id ? "#" + el.id : el.tagName.toLowerCase()) + ` ${Math.round(r.left)}..${Math.round(r.right)}`);
      if (over.length >= 10) break;
    }
    return {
      horizontal_scroll: document.documentElement.scrollWidth > vw + 1,
      overflowing_elements: over,
      visible_text_chars: (document.body.innerText || "").trim().length,
      small_buttons: [...document.querySelectorAll("button")].filter((b) => {
        const r = b.getBoundingClientRect();
        return r.width > 0 && (r.width < 24 || r.height < 24);
      }).map((b) => b.id || b.textContent.trim().slice(0, 20)),
    };
  });
}

async function canvasInfo(page, sel) {
  return page.evaluate((sel) => {
    const c = document.querySelector(sel) || [...document.querySelectorAll("canvas")].sort((a, b) => b.width * b.height - a.width * a.height)[0];
    if (!c) return null;
    try {
      const d = c.getContext("2d").getImageData(0, 0, c.width, c.height).data;
      const seen = new Set();
      let sum = 0;
      for (let i = 0; i < d.length; i += 4 * 61) {
        seen.add(d[i] + "," + d[i + 1] + "," + d[i + 2]);
        sum = (Math.imul(sum, 31) + d[i] * 7 + d[i + 1] * 3 + d[i + 2]) % 1e9;
      }
      return { size: [c.width, c.height], distinct_colours_sampled: Math.min(seen.size, 50), checksum: sum };
    } catch (e) {
      return { size: [c.width, c.height], error: String(e).slice(0, 120) };
    }
  }, sel);
}

async function click(page, sel) {
  const el = page.locator(sel).first();
  if (!(await el.count()) || !(await el.isVisible())) return false;
  return el.click({ timeout: 1500 }).then(() => true, () => false);
}

async function kindChecks(page, kind) {
  const checks = {};
  const frame = { game: "#game", storyboard: "#stage", ui: "#stage" }[kind] || "body";
  const shot = () => page.locator(frame).first().screenshot().catch(() => null);
  if (kind === "storyboard") {
    const a = await shot();
    checks.play_clickable = await click(page, "#play");
    await wait(900);
    const nextFrame = await shot();
    checks.play_changes_frame = !!(a && nextFrame && !same(a, nextFrame));
    await click(page, "#play");
    for (const id of ["#next", "#prev", "#fwd", "#back"]) checks[id.slice(1) + "_clickable"] = await click(page, id);
    checks.time_shown = (await page.locator("#time").count()) > 0;
    await click(page, "#contact");
    checks.contact_sheet_opens = await page.locator("#sheet").isVisible().catch(() => false);
    await click(page, "#contact");
  } else if (kind === "game") {
    const c0 = await canvasInfo(page, "#game");
    checks.canvas_drawn = !!(c0 && c0.distinct_colours_sampled > 1);
    // A platformer can be stationary until the first input.
    await page.locator("#game").focus();
    await page.keyboard.down("ArrowRight");
    await wait(320);
    await page.keyboard.up("ArrowRight");
    const c1 = await canvasInfo(page, "#game");
    checks.canvas_changes_over_time = !!(Number.isFinite(c0?.checksum) && Number.isFinite(c1?.checksum) && c0.checksum !== c1.checksum);

    for (const key of ["ArrowRight", "Space", "ArrowLeft"]) await page.keyboard.press(key);
    checks.pause_clickable = await click(page, "#pause");
    await wait(200);
    const p0 = await canvasInfo(page, "#game");
    await wait(400);
    const p1 = await canvasInfo(page, "#game");
    checks.pause_stops_canvas = !!(Number.isFinite(p0?.checksum) && Number.isFinite(p1?.checksum) && p0.checksum === p1.checksum);
    await click(page, "#pause");
    checks.restart_clickable = await click(page, "#restart");
    await wait(400);
    const r = await canvasInfo(page, "#game");
    checks.restart_redraws = !!(r && r.distinct_colours_sampled > 1);
  } else if (kind === "ui") {
    if (await page.locator("#compare").isVisible()) {
      checks.compare_clickable = await click(page, "#compare");
      await wait(300);
      checks.compare_on = await page.locator("#compare").getAttribute("aria-pressed") === "true";
      await click(page, "#compare");
      checks.compare_off = await page.locator("#compare").getAttribute("aria-pressed") === "false";
    }
    for (const b of await page.locator("#widths button:visible, #views button:visible").all()) await b.click({timeout:1500});
    // Reload preserves the selected width and view. Compare that view with itself.
    await wait(800);
    const a = await shot();
    checks.reload_clickable = await click(page, "#reload");
    await wait(800);
    checks.reload_preserves_selected_view = same(a, await shot());
  } else if (kind === "diagram") {
    const n = await page.evaluate(() => {
      const s = [...document.querySelectorAll("svg")].sort((a, b) => b.querySelectorAll("*").length - a.querySelectorAll("*").length)[0];
      return s ? s.querySelectorAll("rect, path, text").length : 0;
    });
    checks.svg_drawn = n > 3;
  }
  return checks;
}

let browser;
try {
  browser = await pw[browserName].launch();
} catch (e) {
  const msg = "could not start a browser: " + String(e.message || e).split("\n")[0];
  console.error(msg);
  if (summaryFile) fs.writeFileSync(summaryFile, JSON.stringify({ verdict: "pending", reason: msg, real_browser: false }, null, 1));
  process.exit(2);
}

const results = [];
let failed = false;
for (const p of pages) {
  const html = fs.readFileSync(p.file, "utf8");
  const kind = p.kind || detectKind(html);
  for (const vp of VIEWPORTS) {
    const ctx = await browser.newContext({ viewport: { width: vp.width, height: vp.height }, offline: true });
    const blocked = [];
    await ctx.route("**/*", (route) => {
      const u = route.request().url();
      if (/^(file|data|blob|about):/.test(u)) return route.continue();
      blocked.push(u.slice(0, 160));
      return route.abort();
    });
    const page = await ctx.newPage();
    const errors = [];
    page.on("pageerror", (e) => errors.push("pageerror: " + e.message.slice(0, 200)));
    page.on("console", (m) => m.type() === "error" && errors.push("console.error: " + m.text().slice(0, 200)));
    const r = { file: p.file, mode: p.mode, kind, viewport: vp.name, width: vp.width, browser: browserName,
                browser_version: browser.version(), real_browser: true };
    try {
      await page.goto(pathToFileURL(path.resolve(p.file)).href, { waitUntil: "load" });
      await wait(1000);
      r.title = await page.title();
      r.layout = await layout(page);
      if (p.mode === "template-without-content") {
        const text = (await page.evaluate(() => document.body.innerText || "")).slice(0, 4000);
        r.missing_content_message = /(missing|no (storyboard|diagram|design|game|content)[^.]{0,40}found|content file)/i.test(text);
        r.message_excerpt = (text.match(/[^\n]*(missing|found)[^\n]*/i) || [""])[0].slice(0, 160);
      } else {
        r.checks = await kindChecks(page, kind);
      }
      const before = errors.length;
      for (const btn of (await page.locator("button:visible").all()).slice(0, 40)) await btn.click({ timeout: 1000 }).catch(() => {});
      await wait(300);
      r.errors_after_all_clicks = errors.length - before;
      if (outDir) {
        const tag = p.mode === "preview" ? "" : "empty_";
        r.screenshot = path.join(outDir, `${path.basename(p.file).replace(/\.html?$/, "")}_${tag}${vp.name}.png`);
        await page.screenshot({ path: r.screenshot, fullPage: true });
      }
    } catch (e) {
      errors.push("check failed: " + String(e).slice(0, 200));
    }
    r.errors = errors;
    r.offline_requests_blocked = blocked;
    const checkFailures = Object.entries(r.checks || {}).filter(([, v]) => v === false).map(([k]) => k);
    r.failures = [
      ...(errors.length ? ["javascript errors"] : []),
      ...(blocked.length ? ["network request while offline"] : []),
      ...(r.layout && r.layout.horizontal_scroll ? ["horizontal scroll"] : []),
      ...(r.layout && r.layout.overflowing_elements.length ? ["visible overflow"] : []),
      ...(r.layout && !r.layout.visible_text_chars ? ["no visible text"] : []),
      ...(p.mode === "template-without-content" && !r.missing_content_message ? ["no missing-content message"] : []),
      ...(kind === "unknown" && p.mode === "preview" ? ["unknown preview kind (pass page.html=kind)"] : []),
      ...checkFailures,
    ];
    r.ok = r.failures.length === 0;
    if (!r.ok) failed = true;
    results.push(r);
    console.log(JSON.stringify(r));
    await ctx.close();
  }
}
await browser.close();
if (summaryFile) {
  fs.writeFileSync(summaryFile, JSON.stringify({ verdict: failed ? "failed" : "passed", real_browser: true, browser: browserName,
    pages: pages.length, results }, null, 1));
}
process.exit(failed ? 1 : 0);
