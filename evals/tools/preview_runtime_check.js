#!/usr/bin/env node
// DOM-level runtime check for preview pages, using jsdom (npm package "jsdom", not a real browser).
// Usage: NODE_PATH=<dir with node_modules> node evals/tools/preview_runtime_check.js page.html [page2.html ...]
// For each page: runs its scripts, waits for timers/animation frames, records uncaught errors and
// console.error calls, counts controls, clicks every button once (reset-like buttons last), types into
// range/number inputs, fires resize at 360 and 1280 px, then reports JSON lines.
// jsdom has no layout engine, canvas pixels or media playback: widths are simulated by resize events
// only, and anything that depends on layout or rendering is NOT tested here.
const fs = require("fs");
const path = require("path");
const { JSDOM, VirtualConsole } = require("jsdom");

const wait = (ms) => new Promise((r) => setTimeout(r, ms));

let current = null; // errors list of the page being checked, for async failures
process.on("unhandledRejection", (e) => current && current.push("unhandled rejection: " + String(e && (e.message || e)).slice(0, 200)));
process.on("uncaughtException", (e) => current && current.push("uncaught (async): " + String(e && (e.message || e)).slice(0, 200)));

async function check(file) {
  const html = fs.readFileSync(file, "utf8");
  const errors = [];
  current = errors;
  const vc = new VirtualConsole();
  vc.on("jsdomError", (e) => {
    const msg = String(e && (e.message || e));
    if (/Not implemented: (HTMLCanvasElement|HTMLMediaElement|window\.scrollTo|navigation)/.test(msg)) return; // jsdom gaps
    errors.push("jsdom: " + msg.slice(0, 200));
  });
  vc.on("error", (...a) => errors.push("console.error: " + a.join(" ").slice(0, 200)));
  const stub = (w) => {
    // minimal stubs for APIs jsdom lacks, so a page is not marked broken for using them
    w.HTMLCanvasElement.prototype.getContext = function () {
      const canvas = this;
      return new Proxy({}, { get: (t, k) => (k in t ? t[k] : k === "canvas" ? canvas : () => ({ addColorStop() {} })), set: (t, k, v) => ((t[k] = v), true) });
    };
    // copy buttons: jsdom has neither execCommand nor a clipboard
    w.document.execCommand = () => true;
    try { Object.defineProperty(w.navigator, "clipboard", { value: { writeText: async () => {} }, configurable: true }); } catch {}
    w.matchMedia = () => ({ matches: false, media: "", addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {} });
    w.addEventListener("error", (e) => errors.push("uncaught: " + (e.message || e.error)));
  };
  const dom = new JSDOM(html, { runScripts: "dangerously", pretendToBeVisual: true, url: "file://" + path.resolve(file), virtualConsole: vc, beforeParse: stub });
  const w = dom.window;
  await wait(600);
  const doc = w.document;
  const controls = {
    buttons: doc.querySelectorAll("button").length,
    ranges: doc.querySelectorAll('input[type="range"]').length,
    selects: doc.querySelectorAll("select").length,
    iframes: doc.querySelectorAll("iframe").length,
    svg: doc.querySelectorAll("svg").length,
    canvas: doc.querySelectorAll("canvas").length,
  };
  const before = errors.length;
  const buttons = [...doc.querySelectorAll("button")];
  buttons.sort((a, b) => /reset|restart/i.test(a.textContent) - /reset|restart/i.test(b.textContent));
  let clicked = 0;
  for (const b of buttons.slice(0, 40)) {
    try { b.click(); clicked++; } catch (e) { errors.push("click threw: " + e.message); }
    await wait(20);
  }
  for (const r of [...doc.querySelectorAll('input[type="range"]:not(:disabled), input[type="number"]:not(:disabled)')].slice(0, 20)) {
    try { r.value = r.max || "1"; r.dispatchEvent(new w.Event("input", { bubbles: true })); r.dispatchEvent(new w.Event("change", { bubbles: true })); }
    catch (e) { errors.push("input threw: " + e.message); }
  }
  for (const width of [360, 1280]) {
    Object.defineProperty(w, "innerWidth", { value: width, configurable: true });
    w.dispatchEvent(new w.Event("resize"));
    await wait(50);
  }
  await wait(300);
  const text = doc.body ? doc.body.textContent.replace(/\s+/g, " ").trim() : "";
  const result = { file, ok: errors.length === 0, errors: errors.slice(0, 8), errors_after_interaction: errors.length - before,
                   controls, clicked, body_text_chars: text.length, title: doc.title };
  w.close();
  return result;
}

(async () => {
  for (const f of process.argv.slice(2)) {
    try { console.log(JSON.stringify(await check(f))); }
    catch (e) { console.log(JSON.stringify({ file: f, ok: false, errors: ["harness: " + e.message] })); }
  }
  process.exit(0);
})();
