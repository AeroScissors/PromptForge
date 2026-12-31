#!/usr/bin/env node
// Usage: node todo.js add "text" [--due YYYY-MM-DD]
//        node todo.js list
const fs = require("fs");
const FILE = process.env.TODO_FILE || "todos.json";

const load = () => (fs.existsSync(FILE) ? JSON.parse(fs.readFileSync(FILE, "utf8")) : []);
const save = (items) => fs.writeFileSync(FILE, JSON.stringify(items, null, 2));
// Local YYYY-MM-DD for today, so "due today" compares as equal, not late.
const today = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; };
const isLate = (t) => Boolean(t.due) && t.due < today();

const [cmd, ...args] = process.argv.slice(2);

if (cmd === "add") {
  const i = args.indexOf("--due");
  const due = i === -1 ? null : args.splice(i, 2)[1];
  save([...load(), { text: args.join(" "), due }]);
} else if (cmd === "list") {
  load().forEach((t, n) => console.log(`${n + 1}. ${t.text}${t.due ? ` (due ${t.due})` : ""}`));
} else {
  console.error("Unknown command");
  process.exitCode = 1;
}
