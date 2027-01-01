"""Regression tests for the defects corrected in G5. Each fails on G4: PF_CANDIDATE=<G4 folder> python -m unittest test_g5"""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

EVALS = Path(__file__).resolve().parents[1]
SKILL = Path(os.environ.get("PF_CANDIDATE", EVALS.parent / "technical-prompt"))
if (EVALS.parent / "candidates/E").is_dir() and "PF_CANDIDATE" not in os.environ:
    raise unittest.SkipTest("the native test kit ships candidate E")
sys.path.insert(0, str(EVALS / "tools"))
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None


def text(name):
    return (SKILL / name).read_text(encoding="utf-8")


class Instructions(unittest.TestCase):
    def test_host_variable_only_where_the_host_replaces_it(self):
        self.assertIn("${CLAUDE_SKILL_DIR}/assets", text("SKILL.md"))
        for f in (SKILL / "references").glob("*.md"):
            self.assertNotIn("${CLAUDE", f.read_text(encoding="utf-8"), f.name)

    def test_help_contract_has_one_default_prefix(self):
        row = next(l for l in text("SKILL.md").splitlines() if l.startswith("| **Help**"))
        for part in ("Exactly five example commands and nothing else", "Every line begins with `/technical-prompt`", "Do not run them"):
            self.assertIn(part, row)

    def test_plain_change_request_is_announced_before_editing(self):
        row = next(l for l in text("SKILL.md").splitlines() if l.startswith("| A plain change request"))
        self.assertIn("treat it as Implement and make that the first line of the final reply", row)

    def test_bash_is_the_first_choice_for_joining_a_preview(self):
        guide = text("references/preview.md")
        self.assertIn("with the Bash tool whenever you have one, on Windows too", guide)
        self.assertLess(guide.index("`cat "), guide.index("`[IO.File]"))

    def test_checks_follow_the_state_left_by_the_previous_step(self):
        body = text("SKILL.md").split("## 6.")[1].split("## 7.")[0]
        bullets = [l for l in body.splitlines() if l.startswith("- ")]
        self.assertTrue(any("filters still active" in b and "timestamp" in b for b in bullets))
        self.assertTrue(any("disposable test data" in b and "put it back" in b for b in bullets))
        self.assertLess(max(len(b.split()) for b in bullets), 65, "a verification bullet is too dense to follow")

    def test_interface_guide_covers_the_known_gaps(self):
        guide = text("references/ui-ux.md")
        for part in ("stylesheet it really loads", "| Dark mode |", "before first paint", "removes only this app's own keys"):
            self.assertIn(part, guide)

    def test_quoted_game_distances_are_measured_without_obstacles(self):
        self.assertIn("measure it with targets, walls and other obstacles removed", text("references/games-3d.md"))

    def test_no_rule_contradicts_the_prompt_coming_last(self):
        core = text("SKILL.md")
        self.assertIn("tell the user (for Prompt only, inside the prompt)", core)
        self.assertIn("any suggested follow-ups (not started) go before it, nothing after", core)

    def test_frontmatter_unchanged_from_g4(self):
        self.assertIn("argument-hint:", text("SKILL.md").split("---")[1])
        self.assertLessEqual(len(re.search(r"^description: (.*)$", text("SKILL.md"), re.M)[1]), 1024)


class Join(unittest.TestCase):
    """The commands printed in preview.md must really work, with spaces in the path and with another alphabet."""
    def command(self, start):
        return re.search(r"^`(" + re.escape(start) + r".*)`$", text("references/preview.md"), re.M)

    def run_join(self, start, shell):
        found = self.command(start)
        self.assertIsNotNone(found, "no join command for this shell")
        with tempfile.TemporaryDirectory(prefix="pf join ") as tmp:
            skill, folder = Path(tmp) / "my skill", Path(tmp) / "out put"
            shutil.copytree(SKILL, skill)
            folder.mkdir()
            content = "<script>const STORYBOARD = { title: \"रंग — कला\", shots: [] };</script>"
            (folder / "content.html").write_text(content, encoding="utf-8", newline="\n")
            command = found[1].replace("SKILL_FOLDER", skill.as_posix()).replace("FOLDER", folder.as_posix())
            subprocess.run(shell + [command], check=True, capture_output=True, timeout=60)
            self.assertEqual((folder / "preview.html").read_bytes(), (skill / "assets/storyboard.html").read_bytes() + content.encode())

    def test_posix_shell(self):
        bash = r"C:\Program Files\Git\bin\bash.exe" if os.name == "nt" else shutil.which("bash")
        if not bash or not Path(bash).is_file():
            self.skipTest("no POSIX shell")
        self.run_join("cat ", [bash, "-c"])

    def test_windows_powershell(self):
        if os.name != "nt":
            self.assertIsNotNone(self.command("[IO.File]"), "no join command for this shell")
            self.skipTest("Windows PowerShell only runs on Windows")
        self.run_join("[IO.File]", ["powershell", "-NoProfile", "-Command"])


@unittest.skipUnless(sync_playwright, "playwright for Python is not installed")
class Templates(unittest.TestCase):
    def each(self, template, content, check):
        with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
            app, page = Path(tmp) / "app.html", Path(tmp) / "preview.html"
            app.write_text("<!doctype html><title>real app</title>", encoding="utf-8")
            page.write_bytes((SKILL / f"assets/{template}.html").read_bytes() + content.encode())
            ran = 0
            for name in ("chromium", "firefox"):
                try:
                    browser = getattr(p, name).launch()
                except Exception:
                    continue
                with self.subTest(browser=name):
                    check(browser.new_page(), app.as_uri(), page.as_uri())
                ran += 1
                browser.close()
            if not ran:
                self.skipTest("no browser installed")

    def test_preview_never_touches_saved_data_of_the_real_app(self):
        content = """<template data-name="A"><p id="o"></p><script>
          const first = [localStorage.getItem("notes"), localStorage.length];
          localStorage.setItem("notes", 5); localStorage.theme = "dark"; sessionStorage.setItem("s", "1");
          const mid = [localStorage.getItem("notes"), localStorage.notes, localStorage.getItem("theme"), localStorage.length, localStorage.key(0), Object.keys(localStorage)];
          localStorage.removeItem("notes"); const gone = localStorage.getItem("notes"); localStorage.clear();
          o.textContent = JSON.stringify({ first, mid, gone, end: localStorage.length, db: typeof indexedDB });
        </script></template>"""

        def check(pg, app, preview):
            pg.goto(app)
            pg.evaluate("localStorage.setItem('notes', 'MY REAL NOTES'); localStorage.setItem('other', 'kept')")
            pg.goto(preview)
            pg.wait_for_function("frames[0] && frames[0].document.querySelector('#o')?.textContent")
            seen = pg.evaluate("JSON.parse(frames[0].document.querySelector('#o').textContent)")
            pg.goto(app)
            self.assertEqual(pg.evaluate("[localStorage.getItem('notes'), localStorage.getItem('other'), localStorage.length]"), ["MY REAL NOTES", "kept", 2])
            self.assertEqual(seen, {"first": [None, 0], "mid": ["5", "5", "dark", 2, "notes", ["notes", "theme"]], "gone": None, "end": 0, "db": "undefined"})
        self.each("ui", content, check)

    def test_game_sliders_have_names(self):
        content = "<script>const GAME = { title: 't', params: { speed: [1, 0, 2, 1] }, init: () => ({}), update() {}, draw() {} };</script>"

        def check(pg, app, preview):
            pg.goto(preview)
            self.assertEqual(pg.get_by_role("slider", name="speed").count(), 1)
        self.each("game", content, check)

    def test_controls_are_at_least_24_px_high(self):
        def check(pg, app, preview):
            pg.goto(preview)
            heights = pg.eval_on_selector_all("label, input[type=range]", "e => e.filter(x => x.getClientRects().length).map(x => x.getBoundingClientRect().height)")
            self.assertTrue(heights)
            self.assertGreaterEqual(min(heights), 24)
        self.each("game", "<script>const GAME = { title: 't', params: { speed: [1, 0, 2, 1] }, init: () => ({}), update() {}, draw() {} };</script>", check)
        self.each("storyboard", "<script>const STORYBOARD = { title: 't', shots: [{ seconds: 1, name: 'a', back: '' }] };</script>", check)
        self.each("ui", """<template data-name="A"><p id="p">x</p></template><script type="application/json" id="notes">[{"in":"A","target":"#p","text":"t"}]</script>""", check)

    def test_storyboard_table_never_splits_a_word(self):
        note = "a long review note that makes the last column greedy " * 4
        content = "<script>const STORYBOARD = { title: 't', shots: [{ seconds: 2, name: 'Orange square slides right', camera: 'still', back: '', sound: 'None in the source clip', note: '" + note + "' }] };</script>"

        def check(pg, app, preview):
            pg.set_viewport_size({"width": 1280, "height": 800})
            pg.goto(preview)
            lines = """e => e.map(x => { const r = document.createRange(); r.selectNodeContents(x); return new Set([...r.getClientRects()].map(c => Math.round(c.top))).size })"""
            self.assertEqual(set(pg.eval_on_selector_all("th, td button", lines)), {1})
        self.each("storyboard", content, check)


class Packages(unittest.TestCase):
    def test_five_targets_build_twice_to_the_same_bytes(self):
        import build_candidate
        with tempfile.TemporaryDirectory() as tmp:
            a, b = (build_candidate.build(SKILL, Path(tmp) / n) for n in "ab")
        self.assertEqual(a, b)
        self.assertEqual(len(a["targets"]), 5)


if __name__ == "__main__":
    unittest.main()
