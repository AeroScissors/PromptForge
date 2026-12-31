"""One fresh Codex App Server per project. Only the metered caller can start a turn."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
from threading import Timer

from review_gate import require, REL, NAME
from inventory_2f1 import EXPECTED

MODEL = "gpt-6-sol"


class Server:
    def __init__(self, project):
        self.project = project
        self.serial = 0
        self.events = []
        self.err = tempfile.TemporaryFile()
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("OPENAI_", "CODEX_MCP_", "CODEX_THREAD", "CODEX_SESSION", "CODEX_API"))}
        # A standalone server lacks the desktop registered-core provisioning channel.
        # Keep workspace-write, restricted network and explicit approval policy unchanged.
        env.pop("CODEX_WINDOWS_REGISTERED_CORE", None)
        self.p = subprocess.Popen(["codex", "app-server", "--forced-login-method", "chatgpt",
                                   "-c", "features.multi_agent=false", "-c", "features.multi_agent_v2=false",
                                   "-c", "web_search=\"disabled\"", "-c", "features.memories=false"],
                                  cwd=project, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.err,
                                  env=env, text=True, encoding="utf8")
        self.timer = Timer(360, self.p.kill)
        self.timer.start()

    def close(self):
        self.timer.cancel()
        self.p.stdin.close()
        try:
            self.p.wait(5)
        except subprocess.TimeoutExpired:
            self.p.kill()
            self.p.wait()
        self.p.stdout.close()
        self.err.seek(0)
        self.warnings = [line.split("invalid openai.yaml:")[-1][:180] for line in
                         self.err.read().decode(errors="replace").splitlines()
                         if "invalid openai.yaml" in line or "ignoring" in line and "openai.yaml" in line]
        self.err.close()

    def send(self, payload):
        self.p.stdin.write(json.dumps(payload) + "\n")
        self.p.stdin.flush()

    def receive(self):
        line = self.p.stdout.readline()
        require(line, "App Server closed")
        event = json.loads(line)
        if "method" in event and "id" in event:
            self.send({"id": event["id"], "error": {"code": -32601, "message": "No interactive approvals"}})
            raise RuntimeError("unexpected server request")
        if event.get("method") in ("turn/started", "turn/completed", "item/started", "item/completed",
                                   "thread/tokenUsage/updated", "error", "model/rerouted", "turn/diff/updated"):
            self.events.append(event)
        return event

    def call(self, method, **params):
        self.serial += 1
        self.send(dict(id=self.serial, method=method, params=params))
        while True:
            event = self.receive()
            if event.get("id") == self.serial:
                if "error" in event:
                    raise ValueError(method + " " + str(event["error"].get("message", ""))[:180])
                return event["result"]

    def inspect(self):
        self.call("initialize", clientInfo={"name": "pf_validation", "version": "1"})
        self.send(dict(method="initialized"))
        account = self.call("account/read", refreshToken=False)["account"]
        require(account and account["type"] == "chatgpt", "ChatGPT subscription required")
        limits = self.call("account/rateLimits/read")["rateLimits"]
        require(all(limits[k] and 0 <= limits[k]["usedPercent"] < 100 for k in ("primary", "secondary")),
                "usage limit reached or unknown")
        models = self.call("model/list")["data"]
        require(any(m["id"] == MODEL for m in models), "model not available")
        model = next(m for m in models if m["id"] == MODEL)
        self.effort = "low" if any(o["reasoningEffort"] == "low" for o in model["supportedReasoningEfforts"]) else model["defaultReasoningEffort"]
        row, = self.call("skills/list", cwds=[str(self.project)], forceReload=True)["data"]
        require(not row.get("errors") and Path(row["cwd"]).resolve() == self.project, "cwd")
        s, = [s for s in row["skills"] if s["name"] == NAME]
        path = self.project / REL
        require(s["enabled"] and s["scope"] == "repo" and Path(s["path"]).resolve() == path, "inventory")
        iface = s.get("interface") or {}
        require(all(iface.get(k) == v for k, v in EXPECTED.items()) and all(
            Path(iface[k]).resolve() == path.parent / "assets/icon.svg" for k in ("iconSmall", "iconLarge")), "interface")
        return dict(installed=True, discovered=True, enabled=True, metadata_accepted=True,
                    interface=EXPECTED, both_icons=True, scope="repo", account="chatgpt", available=True)

    def verify_shell(self, scratch):
        import shutil
        command = ([shutil.which("powershell.exe"), "-NoProfile", "-Command",
                    "(Get-Content .agents/skills/technical-prompt/SKILL.md -First 1)"]
                   if os.name == "nt" else ["head", "-1", REL])
        result = self.call("command/exec", command=command, cwd=str(self.project),
                           sandboxPolicy=dict(type="workspaceWrite", networkAccess=False, writableRoots=[str(scratch)],
                                              excludeSlashTmp=True, excludeTmpdirEnvVar=True), timeoutMs=15000)
        require(result["exitCode"] == 0 and result["stdout"].strip() == "---", "sandbox failed")

    def start(self, scratch):
        result = self.call("thread/start", cwd=str(self.project), ephemeral=True, model=MODEL,
                           modelProvider="openai", approvalPolicy="never", sandbox="workspace-write",
                           config={"sandbox_workspace_write.writable_roots": [str(scratch)]},
                           developerInstructions="Use " + str(scratch) + " as the session scratchpad for any preview artifacts.")
        require(result["modelProvider"] == "openai" and result["model"] == MODEL and
                Path(result["cwd"]).resolve() == self.project and result["sandbox"]["type"] == "workspaceWrite"
                and not result["sandbox"].get("networkAccess") and result["approvalPolicy"] == "never", "thread setup")
        self.thread = result["thread"]["id"]
        return dict(model=result["model"], provider=result["modelProvider"], sandbox=result["sandbox"]["type"],
                    network=False, approval="never", effort=self.effort)

    def one_turn(self, request, scratch):
        require(not getattr(self, "started", False), "single turn only")
        self.started = True
        self.call("turn/start", threadId=self.thread, input=request, effort=self.effort,
                  sandboxPolicy=dict(type="workspaceWrite", networkAccess=False, writableRoots=[str(scratch)],
                                     excludeSlashTmp=True, excludeTmpdirEnvVar=True))
        while not any(e["method"] == "turn/completed" for e in self.events):
            self.receive()
        return self.events
