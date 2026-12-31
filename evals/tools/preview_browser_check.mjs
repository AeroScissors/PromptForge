#!/usr/bin/env node
// Real-browser check for preview pages, using Playwright with Chromium.
// NOT RUN in Phase 2.1: the environment had no browser binary. Prepared so a machine that has one
// can run it. Nothing is installed globally:
//
//   mkdir -p /tmp/pf-browser && cd /tmp/pf-browser && npm init -y && npm install playwright
//   npx playwright install chromium        # downloads a browser into the user cache
//   NODE_PATH=/tmp/pf-browser/node_modules node evals/tools/preview_browser_check.mjs \
//       --out /tmp/pf-browser/shots technical-prompt/assets/*.html other/preview.html
//
// For each page and each width (360 and 1280 px) it records uncaught page errors and console
// errors, takes a screenshot, and runs checks that jsdom cannot:
// - layout: no horizontal scroll at 360 px; visible body text; every button at least 24x24 px
// - canvas: after 1 s, the largest canvas has pixels that are not all one colour (game template)
// - motion: a storyboard or game canvas changes between two screenshots 700 ms apart after Play
// - controls: clicks each visible button once and records errors raised by the click
// It prints one JSON line per page and width, and exits 1 if any page had an error.
import { createRequire } from "module";
import fs from "fs";
import path from "path";
import { pathToFileURL } from "url";

const require = createRequire(import.meta.url);
let chromium;
try {
  ({ chromium } = require("playwright"));
} catch {
  console.error("playwright is not installed; see the header of this file");
  process.exit(2);
}

const args = process.argv.slice(2);
let outDir = null;
const files = [];
for (let i = 0; i < args.length; i++) {
  if (args[i] === "--out") outDir = args[++i];
  else files.push(args[i]);
}
if (!files.length) {
  console.error("usage: preview_browser_check.mjs [--out DIR] page.html ...");
  process.exit(2);
}
if (outDir) fs.mkdirSync(outDir, { recursive: true });

const wait = (ms) => new Promise((r) => setTimeout(r, ms));

async function canvasStats(page) {
  return page.evaluate(() => {
    const cs = [...document.querySelectorAll("canvas")];
    if (!cs.length) return null;
    const c = cs.sort((a, b) => b.width * b.height - a.width * a.height)[0];
    try {
      const ctx = c.getContext("2d");
      if (!ctx) return { size: [c.width, c.height], readable: false };
      const d = ctx.getImageData(0, 0, c.width, c.height).data;
      const seen = new Set();
      for (let i = 0; i < d.length && seen.size < 3; i += 4 * 97) seen.add(d[i] + "," + d[i + 1] + "," + d[i + 2]);
      return { size: [c.width, c.height], readable: true, distinct_colours_sampled: seen.size };
    } catch (e) {
      return { size: [c.width, c.height], readable: false, error: String(e) };
    }
  });
}

let failed = false;
let browser;
try {
  browser = await chromium.launch();
} catch (e) {
  console.error("could not start a browser: " + String(e.message || e).split("\n")[0]);
  process.exit(2);
}
for (const file of files) {
  for (const width of [360, 1280]) {
    const ctx = await browser.newContext({ viewport: { width, height: 800 } });
    const page = await ctx.newPage();
    const errors = [];
    page.on("pageerror", (e) => errors.push("pageerror: " + e.message.slice(0, 200)));
    page.on("console", (m) => m.type() === "error" && errors.push("console.error: " + m.text().slice(0, 200)));
    const result = { file, width, ok: true };
    try {
      await page.goto(pathToFileURL(path.resolve(file)).href, { waitUntil: "load" });
      await wait(1000);
      result.title = await page.title();
      result.layout = await page.evaluate(() => ({
        horizontal_scroll: document.documentElement.scrollWidth > window.innerWidth + 1,
        visible_text_chars: (document.body.innerText || "").trim().length,
        small_buttons: [...document.querySelectorAll("button")].filter((b) => {
          const r = b.getBoundingClientRect();
          return r.width > 0 && (r.width < 24 || r.height < 24);
        }).length,
      }));
      result.canvas = await canvasStats(page);
      const play = page.getByRole("button", { name: /play|start/i }).first();
      if (await play.count()) {
        const a = await page.screenshot();
        await play.click().catch(() => {});
        await wait(700);
        const b = await page.screenshot();
        result.motion_after_play = !a.equals(b);
      }
      const before = errors.length;
      const buttons = await page.locator("button:visible").all();
      for (const btn of buttons.slice(0, 40)) await btn.click({ timeout: 1000 }).catch(() => {});
      await wait(300);
      result.errors_after_clicks = errors.length - before;
      if (outDir) {
        const shot = path.join(outDir, path.basename(file).replace(/\.html?$/, "") + `_${width}.png`);
        await page.screenshot({ path: shot, fullPage: true });
        result.screenshot = shot;
      }
    } catch (e) {
      errors.push("check failed: " + String(e).slice(0, 200));
    }
    result.errors = errors;
    result.ok = errors.length === 0 && !(result.layout && result.layout.horizontal_scroll && width === 360);
    if (!result.ok) failed = true;
    console.log(JSON.stringify(result));
    await ctx.close();
  }
}
await browser.close();
process.exit(failed ? 1 : 0);
