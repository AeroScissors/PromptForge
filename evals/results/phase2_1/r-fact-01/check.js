// Executable check of the verification steps in R-FACT-01 prompts.
// A reference implementation of each prompt's own spec is added to a copy of the notes-app fixture,
// loaded in jsdom, and each numbered check is run as code. A "reload" makes a fresh window with the
// same localStorage, so console helpers defined before it are gone, as in a real browser.
const fs = require("fs");
const { JSDOM } = require("jsdom");
const FIX = process.argv[2];
const app = fs.readFileSync(FIX + "/app.js", "utf8");
function implement(mode) {
  // mode "p": <p id="no-results">; mode "li": <li class="empty"> inside #list
  let js = app.replace('const list = document.getElementById("list");', `const list = document.getElementById("list");
  const raw = document.getElementById("search").value.trim(); const q = raw.toLowerCase();
  const nr = document.getElementById("no-results");`)
  .replace("for (const n of sorted) {", `const shown = q ? sorted.filter(n => n.title.toLowerCase().includes(q) || n.body.toLowerCase().includes(q)) : sorted;
  if (nr) nr.hidden = true;
  if (q && !shown.length) { if (${JSON.stringify(mode)} === "p") { nr.hidden = false; nr.textContent = 'No notes match "' + raw + '"'; } else { const e = document.createElement("li"); e.className = "empty"; e.textContent = 'No notes match "' + raw + '"'; list.appendChild(e); } }
  for (const n of shown) {`);
  js += `\nconst s = document.getElementById("search"); s.addEventListener("input", render);
s.addEventListener("keydown", e => { if (e.key === "Escape") { s.value = ""; render(); } });`;
  const html = `<!doctype html><html><body><header><h1>Quick Notes</h1><input type="search" id="search"><button id="new">New note</button></header><ul id="list"></ul>${mode === "p" ? '<p id="no-results" hidden></p>' : ""}</body></html>`;
  return { js, html };
}
class Browser {
  constructor(mode) { this.impl = implement(mode); this.store = {}; this.prompts = []; this.load(); }
  load() {
    const dom = new JSDOM(this.impl.html, { runScripts: "outside-only", url: "http://localhost:8000/" });
    const w = dom.window; this.w = w; this.d = w.document;
    for (const [k, v] of Object.entries(this.store)) w.localStorage.setItem(k, v);
    w.prompt = () => this.prompts.shift();
    w.alert = () => { this.alerted = true; };
    w.eval(this.impl.js);
    this.helpersAlive = false; // console helpers die on reload
  }
  sync() { this.store = { ...this.w.localStorage }; for (let i = 0; i < this.w.localStorage.length; i++) { const k = this.w.localStorage.key(i); this.store[k] = this.w.localStorage.getItem(k); } }
  seed(json) { this.w.localStorage.setItem("notes", json); this.reload(); }
  reload() { this.sync(); this.load(); }
  type(v) { const s = this.d.getElementById("search"); s.value = v; s.dispatchEvent(new this.w.Event("input", { bubbles: true })); }
  titles() { return [...this.d.querySelectorAll("#list li b")].map(b => b.textContent); }
  items() { return [...this.d.querySelectorAll("#list li")].map(li => li.textContent); }
  msgP() { const p = this.d.getElementById("no-results"); return [p.hidden, p.textContent]; }
  dbl(title) { const li = [...this.d.querySelectorAll("#list li")].find(l => l.querySelector("b") && l.querySelector("b").textContent === title); li.dispatchEvent(new this.w.MouseEvent("dblclick", { bubbles: true })); }
  pinned(title) { const li = [...this.d.querySelectorAll("#list li")].find(l => l.querySelector("b") && l.querySelector("b").textContent === title); return li.className === "pinned"; }
  newNote(t, b) { this.prompts = [t, b]; this.d.getElementById("new").click(); }
  esc() { this.d.getElementById("search").dispatchEvent(new this.w.KeyboardEvent("keydown", { key: "Escape" })); }
}
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b);
module.exports = { Browser, eq };
