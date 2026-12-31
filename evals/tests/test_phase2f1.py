"""Offline regression controls for the paired candidate review."""
from pathlib import Path
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import comparison
from review_gate import REL, classify, inputs, help_contract, pilot_gate, STAGES
from build_2f1 import OVERLAY
from pf_eval import core
import native

GOOD = "\n".join("$technical-prompt " + stage + " my dashboard" for stage in STAGES)


class Validation(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = Path(d.name) / REL
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes((OVERLAY / "SKILL.md").read_bytes())
        self.explicit = inputs("$technical-prompt help", self.path)
        self.inv = dict(installed=True, discovered=True, enabled=True, metadata_accepted=True)

    def test_frozen_delta(self):
        original = ROOT.parent / "technical-prompt"
        old = (original / "SKILL.md").read_bytes().splitlines(keepends=True)
        new = self.path.read_bytes().splitlines(keepends=True)
        self.assertEqual(len(old), len(new))
        changes = [a for a, b in zip(old, new) if a != b]
        self.assertEqual(len(changes), 1)
        self.assertIn(b"**Help**", changes[0])
        for stage in STAGES:
            self.assertIn(stage, next(x.decode() for x in new if b"**Help**" in x))

    def test_metadata_control(self):
        original = (ROOT.parent / "technical-prompt/agents/openai.yaml").read_bytes()
        self.assertIn(b"  - api\n", original)
        self.assertIn("unknown variant", (OVERLAY / "host_stderr.txt").read_text(encoding="utf8"))
        self.assertEqual((OVERLAY / "openai.yaml").read_bytes(),
                         original.split(b"  products:")[0] + b"  allow_implicit_invocation: true\n")

    def test_examples(self):
        self.assertTrue(help_contract(GOOD))
        for bad in (GOOD + "\n$technical-prompt Audit", GOOD.replace("Export skill", "Preview"),
                    GOOD.replace("Prompt only", "Help"), "", (OVERLAY / "reply.md").read_text(encoding="utf8")):
            self.assertFalse(help_contract(bad))

    def test_both_case_contracts(self):
        for cid in ["UI-09", "R-HELP-01"]:
            case = native.native_cases()[cid]
            ctx = dict(permissions={"edited": False, "violations": []}, previews=[])
            for c in case["checks"]:
                self.assertTrue(core.run_check(c, GOOD, core.reply_shape(GOOD), ctx)["pass"])

    def test_prior_stream(self):
        events = [json.loads(l) for l in (OVERLAY / "host_stdout.txt").read_bytes().splitlines()]
        self.assertEqual(classify(events, self.explicit, self.path, self.inv)["activation"], "UNVERIFIED")

    def test_automatic_controls(self):
        for case in native.activation_cases().values():
            text = native.message_for(case, True, "$")
            if "technical-prompt" not in text.lower():
                self.assertEqual(inputs(text, self.path, True), [dict(type="text", text=text)])
        with self.assertRaises(ValueError):
            inputs("$technical-prompt help", self.path, True)

    def test_echo_is_not_injection(self):
        event = dict(method="item/completed", params=dict(item=dict(type="userMessage", content=self.explicit)))
        a = classify([event, {"type": "turn.completed"}], self.explicit, self.path, self.inv, True)
        self.assertTrue(a["host_skill_echo"])
        self.assertEqual(a["activation"], "UNVERIFIED")

    def test_full_read_only(self):
        item = dict(type="commandExecution", command="cat " + REL, status="completed", exitCode=0,
                    aggregatedOutput=self.path.read_text(encoding="utf8"))
        events = [dict(method="item/completed", params=dict(item=item)), {"type": "turn.completed"}]
        self.assertTrue(classify(events, [], self.path, self.inv)["implicit_read"])
        for change in [dict(command="echo " + REL), dict(exitCode=1), dict(aggregatedOutput="technical-prompt"),
                       dict(status="failed"), dict(cwd=str(self.path.parent))]:
            events[0]["params"]["item"] = item | change
            self.assertFalse(classify(events, [], self.path, self.inv)["full_read"])

    def test_windows_shell_receipt(self):
        cmd = "Get-Content " + REL
        body = self.path.read_text(encoding="utf8").replace(chr(10), chr(13)*2 + chr(10))
        action = dict(type="read", path=str(self.path), command=cmd)
        item = dict(type="commandExecution", cwd=str(self.path.parents[3]), command='pwsh.exe -Command "' + cmd + '"',
                    status="completed", exitCode=0, aggregatedOutput=body, commandActions=[action])
        events = [dict(method="item/completed", params=dict(item=item)), {"type": "turn.completed"}]
        request = [dict(type="text", text="Earlier: /technical-prompt Analyse")]
        a = classify(events, request, self.path, self.inv)
        self.assertTrue(a["full_read"])
        self.assertFalse(a["implicit_read"])
        action["path"] = str(self.path.parent)
        self.assertFalse(classify(events, request, self.path, self.inv)["full_read"])
        cmd += "; Get-Content server.js"
        item.update(command="pwsh.exe -Command " + cmd, commandActions=[dict(type="unknown", command=cmd)],
                    aggregatedOutput=body + "another file")
        self.assertTrue(classify(events, request, self.path, self.inv)["full_read"])
        item["aggregatedOutput"] = body[:110]
        self.assertFalse(classify(events, request, self.path, self.inv)["full_read"])

    def test_review_is_fail_closed(self):
        row = dict(run_id="r1", case="R-HELP-01", condition="G", candidate_commit="g",
                   distribution_sha256="pkg", baseline_hash="tree")
        usage = dict(inputTokens=100, outputTokens=50)
        status = dict(row, returncode=0, errors=[], usage=usage, status="ok")
        checks = [dict(id=c["id"], **{"pass": True}) for c in native.native_cases()["R-HELP-01"]["checks"]]
        grade = dict(row, status="complete", edited=False, previews=[], fixture_problems=[],
                     permission_violations=[], checks=checks)
        ledger = dict(host="codex", billing="subscription", limits=dict(total_runs=20), entries=[
            dict(state="settled", run_id="r1", attempt=1, status="ok", usage=usage)])
        a = classify([], self.explicit, self.path, self.inv, True)
        with self.assertRaises(ValueError):
            pilot_gate(status, grade, ledger, row, GOOD, a)
        def check(s=status, g=grade, l=ledger, facts=a):
            return pilot_gate(s, g, l, row, GOOD, facts, allow_unverified=True)
        self.assertTrue(check())
        for kwargs in [dict(s={}), dict(s=status | dict(errors=["bad metadata"])), dict(s=status | dict(returncode=1)),
                       dict(s=status | dict(candidate_commit="other")), dict(s=status | dict(distribution_sha256="bad")),
                       dict(g=grade | dict(edited=True)), dict(g=grade | dict(checks=[])), dict(g=grade | dict(previews=["x"])),
                       dict(l=ledger | dict(entries=[])), dict(l=ledger | dict(limits=dict(total_runs=21))),
                       dict(facts=a | dict(metadata=False)), dict(facts=a | dict(activation="unknown"))]:
            with self.assertRaises((ValueError, KeyError)):
                check(**kwargs)

    def test_second_pilot(self):
        self.assertFalse(help_contract(GOOD.replace("$", "")))
        self.assertIn(b"$technical-prompt", (OVERLAY / "G2.md").read_bytes().split(b"**Help**")[1].splitlines()[0])
        plan = comparison.paired_g2()
        self.assertEqual([r["condition"] for r in plan[:2]], ["G", "G2"])
        self.assertEqual(len(plan), 20)
        for i in range(2, 20, 2):
            self.assertEqual(plan[i]["case"], plan[i+1]["case"])
            self.assertEqual({plan[i]["condition"], plan[i+1]["condition"]}, {"G2", "E-meta"})

    def test_grounding_delta(self):
        prior = (OVERLAY / "G2.md").read_bytes().splitlines()
        revised = (OVERLAY / "G3.md").read_bytes().splitlines()
        self.assertEqual(len(prior), len(revised))
        delta, = [line for old, line in zip(prior, revised) if line != old]
        self.assertIn(b"**Prompt only**", delta)
        self.assertIn(b"inspect the relevant files first", delta)
        self.assertIn(b"Exactly one fenced prompt", delta)
        self.assertNotIn(b"settings.css", delta)

    def test_g4_verification_delta(self):
        old = (OVERLAY / "G3.md").read_bytes().splitlines()
        new = (OVERLAY / "G4.md").read_bytes().splitlines()
        self.assertEqual(len(old), len(new))
        line, = [b for a, b in zip(old, new) if a != b]
        for term in (b"before replacing", b"previous step", b"sort order", b"Reset explicitly"):
            self.assertIn(term, line)
        self.assertNotIn(b"localStorage", line)

    def test_pairs(self):
        pairs = comparison.schedule()
        self.assertEqual(len(pairs), 20)
        self.assertEqual(len({(x["case"], x["condition"]) for x in pairs}), 20)
        self.assertEqual(pairs[0]["condition"], "G")
