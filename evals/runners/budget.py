"""Persistent usage ledger and budget enforcement for native batches (Phase 2.1.1).

Phase 2.1 checked spend only before a run (a run could exceed what was left) and counted a missing cost
as zero. This ledger replaces that:

  * One ledger per work folder and host (work/ledger/<host>.json), written atomically after every change.
    Restarting the runner reads it back, so a restart never resets spend or run counts.
  * Limits are recorded the first time they are given. A later invocation with different limits is refused
    unless --change-limits is passed; every change is kept in limit_history.
  * Before each run: remaining = total limit - spent - unsettled reservations. The run starts only if the
    remaining amount is at least min_run_usd; its per-run cap is min(per-run limit, remaining), passed to
    the host when the host enforces one.
  * A reservation is written before the host starts. If the runner dies mid-run, the reservation stays and
    counts as spent at its reserved amount (or blocks USD-limited runs if it had none) until reconciled.
  * A finished run with no cost evidence is recorded as cost "unknown". While any unknown entry exists, no
    USD-limited run starts: the runner cannot know what is left.
  * Hosts that report no monetary cost (Codex reports tokens) are limited by run counts only. A USD limit for
    such a host, or for a host version without a per-run cap flag, is refused rather than ignored.
  * cost_kind says what a number is: Claude Code's total_cost_usd is a client-side estimate. With
    --billing subscription it is usage of a plan, not a bill; with api it estimates billable API usage.
    Nothing here guarantees a monetary cap: a host may overshoot its own per-run cap, and the provider's bill
    is the authority.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import tempfile

MIN_RUN_USD = 0.05
COST_KINDS = {"subscription": "estimated_usd_subscription_usage", "api": "estimated_usd_billable_api",
              "unknown": "estimated_usd_billing_unknown"}


class BudgetError(RuntimeError):
    pass


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Ledger:
    def __init__(self, path: str, data: dict):
        self.path = path
        self.data = data

    # ------------------------------------------------------------------ open / save
    @classmethod
    def open(cls, work: str, host: str, *, total_usd=None, per_run_usd=None, total_runs=None, billing="unknown",
             change_limits=False) -> "Ledger":
        path = os.path.join(os.path.abspath(work), "ledger", f"{host}.json")
        given = {"total_usd": total_usd, "per_run_usd": per_run_usd, "total_runs": total_runs}
        if os.path.exists(path):
            data = json.load(open(path, encoding="utf-8"))
            if data.get("host") != host:
                raise BudgetError(f"ledger {path} belongs to host {data.get('host')}")
            rec = data["limits"]
            # Adding a limit where none was recorded, or lowering one, only tightens control and is accepted.
            # Raising a recorded limit, or changing the billing basis, needs --change-limits.
            diff = {k: (rec.get(k), v) for k, v in given.items() if v is not None and rec.get(k) is not None and v > rec[k]}
            if billing != "unknown" and data.get("billing") not in (billing, "unknown"):
                diff["billing"] = (data.get("billing"), billing)
            if diff and not change_limits:
                raise BudgetError("limits differ from the ones recorded for this work folder "
                                  + ", ".join(f"{k}: recorded {a} vs given {b}" for k, (a, b) in diff.items())
                                  + "; pass --change-limits to change them on purpose")
            changes = {k: v for k, v in given.items() if v is not None and rec.get(k) != v}
            if changes or diff:
                data["limit_history"].append({"at": _now(), "from": dict(rec), "to": changes, "billing_from": data.get("billing"),
                                              "raised_with_change_limits": bool(diff)})
                for k, v in changes.items():
                    rec[k] = v
                if billing != "unknown":
                    data["billing"] = billing
        else:
            data = {"host": host, "created": _now(), "billing": billing, "limits": given, "limit_history": [], "entries": []}
        led = cls(path, data)
        led.save()
        return led

    def save(self) -> None:
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(self.path), prefix=".ledger")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(self.data, fh, indent=1)
            fh.write("\n")
        os.replace(tmp, self.path)

    # ------------------------------------------------------------------ accounting
    @property
    def limits(self) -> dict:
        return self.data["limits"]

    def entries(self) -> list[dict]:
        return self.data["entries"]

    def spent_usd(self) -> float:
        """Known costs plus open reservations, counted at their reserved amount (conservative)."""
        total = 0.0
        for e in self.entries():
            if e["state"] == "settled" and e.get("cost_usd") is not None:
                total += e["cost_usd"]
            elif e["state"] == "reserved" and e.get("reserved_usd") is not None:
                total += e["reserved_usd"]
        return round(total, 6)

    def unknown(self) -> list[dict]:
        """Entries whose cost cannot be known: settled without cost evidence, or an open reservation without an amount."""
        return [e for e in self.entries() if (e["state"] == "settled" and e.get("cost_usd") is None and e.get("cost_observable"))
                or (e["state"] == "reserved" and e.get("reserved_usd") is None and e.get("cost_observable"))]

    def open_reservations(self) -> list[dict]:
        return [e for e in self.entries() if e["state"] == "reserved"]

    def runs_started(self) -> int:
        return len(self.entries())

    def remaining_usd(self) -> float | None:
        if self.limits.get("total_usd") is None:
            return None
        return round(self.limits["total_usd"] - self.spent_usd(), 6)

    def attempts_for(self, run_id: str) -> int:
        return sum(1 for e in self.entries() if e["run_id"] == run_id)

    # ------------------------------------------------------------------ decisions
    def can_start(self, *, cost_observable: bool, host_caps_runs: bool) -> tuple[bool, float | None, str | None]:
        """-> (ok, per-run cap to pass to the host or None, reason when not ok)."""
        lim = self.limits
        if lim.get("total_runs") is not None and self.runs_started() >= lim["total_runs"]:
            return False, None, f"total run limit {lim['total_runs']} reached (ledger counts {self.runs_started()} started attempts)"
        if lim.get("total_usd") is None and lim.get("per_run_usd") is None:
            return True, None, None
        if not cost_observable:
            return False, None, "this host reports no monetary cost, so a USD limit cannot be enforced; use --max-total-runs"
        if not host_caps_runs:
            return False, None, "this host version has no per-run budget flag, so a USD limit cannot be enforced"
        if self.unknown():
            ids = ", ".join(f"{e['run_id']}#{e['attempt']}" for e in self.unknown())
            return False, None, f"cost evidence unavailable for {ids}; record it with `ledger reconcile` before spending more"
        cap = lim.get("per_run_usd")
        if lim.get("total_usd") is not None:
            remaining = self.remaining_usd()
            if remaining < MIN_RUN_USD:
                return False, None, f"budget exhausted: {remaining:.2f} USD left of {lim['total_usd']:.2f}"
            cap = remaining if cap is None else min(cap, remaining)
        return True, round(cap, 4) if cap is not None else None, None

    def reserve(self, run_id: str, attempt: int, cap_usd: float | None, cost_observable: bool) -> dict:
        e = {"run_id": run_id, "attempt": attempt, "state": "reserved", "reserved_usd": cap_usd, "started": _now(),
             "cost_observable": cost_observable, "cost_usd": None, "cost_kind": None, "usage": None, "status": None}
        self.entries().append(e)
        self.save()
        return e

    def settle(self, entry: dict, *, status: str, cost_usd: float | None, usage=None) -> dict:
        entry.update({"state": "settled", "status": status, "finished": _now(), "usage": usage,
                      "cost_usd": cost_usd if entry["cost_observable"] else None})
        if not entry["cost_observable"]:
            entry["cost_kind"] = "not_reported_by_host"
        elif cost_usd is None:
            entry["cost_kind"] = "unknown"
        else:
            entry["cost_kind"] = COST_KINDS.get(self.data.get("billing", "unknown"), COST_KINDS["unknown"])
        self.save()
        return entry

    def reconcile(self, run_id: str, attempt: int, cost_usd: float, note: str) -> dict:
        for e in self.entries():
            if e["run_id"] == run_id and e["attempt"] == attempt:
                e.update({"state": "settled", "cost_usd": cost_usd, "cost_kind": "reconciled_by_hand", "reconcile_note": note,
                          "reconciled": _now()})
                self.save()
                return e
        raise BudgetError(f"no ledger entry {run_id}#{attempt}")

    def summary(self) -> dict:
        by_kind: dict[str, int] = {}
        for e in self.entries():
            k = e.get("cost_kind") or ("open_reservation" if e["state"] == "reserved" else "none")
            by_kind[k] = by_kind.get(k, 0) + 1
        return {"host": self.data["host"], "billing": self.data.get("billing"), "limits": self.limits,
                "attempts_started": self.runs_started(), "spent_usd_conservative": self.spent_usd(),
                "remaining_usd": self.remaining_usd(), "unknown_cost_attempts": len(self.unknown()),
                "open_reservations": len(self.open_reservations()), "entries_by_cost_kind": by_kind}
