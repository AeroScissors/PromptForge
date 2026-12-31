const test = require("node:test");
const assert = require("node:assert");
const { execFileSync } = require("node:child_process");
const fs = require("fs"), os = require("os"), path = require("path");

test("lists items with their due date", () => {
  const TODO_FILE = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "todo-")), "t.json");
  const run = (...a) => execFileSync("node", [path.join(__dirname, "todo.js"), ...a], { env: { ...process.env, TODO_FILE } }).toString();
  run("add", "pay rent", "--due", "2020-01-01");
  run("add", "read book");
  assert.strictEqual(run("list"), "1. pay rent (due 2020-01-01)\n2. read book\n");
});
