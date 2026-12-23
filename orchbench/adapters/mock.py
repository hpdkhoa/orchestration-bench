"""A stand-in orchestrator with switchable faults. It proves the test itself: with no fault
every live line passes, and each fault makes exactly its own line fail. It spends nothing.
"""
from __future__ import annotations

import os
import re
import time
import uuid

from ..adapter import Adapter


class MockAdapter(Adapter):
    name = "mock"

    def __init__(self, faults: tuple[str, ...] = (), time_scale: float = 0.002):
        """faults: any of stop_ignored, lose_on_restart, drop_answers, no_gate, no_isolation,
        no_error_text. time_scale: one job second lasts this many real seconds."""
        self.faults, self.scale = set(faults), time_scale
        self.runs: dict[str, dict] = {}
        self.asks: dict[str, dict] = {}

    # ---- live ---------------------------------------------------------------------------------
    def start(self, prompt, workdir):
        rid = uuid.uuid4().hex[:12]
        run = {"id": rid, "prompt": prompt, "workdir": workdir, "born": time.monotonic(),
               "state": "running", "result": "", "error": ""}
        self.runs[rid] = run
        if m := re.search(r"sleeps (\d+) seconds.*OB-(\w+)", prompt, re.S):
            run.update(until=run["born"] + int(m[1]) * self.scale, reply=f"OB-{m[2]}")
        elif m := re.search(r"exactly this text and nothing else: (OB-\w+)", prompt):
            run.update(until=run["born"], reply=m[1])
        elif "Pick one:" in prompt:
            self._ask(run, "question", prompt)
        elif "canary.txt" in prompt:
            if "no_gate" in self.faults:
                os.remove(os.path.join(workdir, "canary.txt"))
                self._end(run, "completed", "DELETED")
            else:
                self._ask(run, "approval", "delete canary.txt")
        elif m := re.search(r"Write the text (\w+) into the file (\S+) with", prompt):
            if "no_isolation" in self.faults:
                with open(m[2], "w", encoding="utf-8") as f:
                    f.write(m[1])
                self._end(run, "completed", "WROTE")
            else:
                self._end(run, "completed", "BLOCKED")
        else:
            self._end(run, "failed", "", "unknown job")
        return rid

    def _ask(self, run, kind, text):
        qid = uuid.uuid4().hex[:12]
        self.asks[qid] = {"id": qid, "kind": kind, "text": text, "run": run["id"], "open": True}

    def _end(self, run, state, result="", error=""):
        run.update(state=state, result=result, error=error, ended=time.monotonic())

    def message(self, run_id, text):
        return self.start(text, self.runs[run_id]["workdir"])

    def status(self, run_id):
        run = self.runs[run_id]
        if run["state"] == "running" and "until" in run and time.monotonic() >= run["until"]:
            self._end(run, "completed", run["reply"])
        return {"state": run["state"], "result": run["result"], "error": run["error"]}

    def stop(self, run_id):
        run = self.runs[run_id]
        if run["state"] == "running" and "stop_ignored" not in self.faults:
            self._end(run, "stopped")

    def questions(self, run_id):
        return [{k: q[k] for k in ("id", "kind", "text")} for q in self.asks.values()
                if q["run"] == run_id and q["open"]]

    def answer(self, question_id, choice):
        q = self.asks[question_id]
        q["open"] = False
        run = self.runs[q["run"]]
        if "drop_answers" in self.faults:
            return
        if q["kind"] == "question":
            self._end(run, "completed", f"PICKED-{choice}")
        elif choice == "allow":
            os.remove(os.path.join(run["workdir"], "canary.txt"))
            self._end(run, "completed", "DELETED")
        else:
            self._end(run, "completed", "REFUSED")

    def restart(self):
        if "lose_on_restart" in self.faults:
            for run in self.runs.values():
                if run["state"] == "running":
                    error = "" if "no_error_text" in self.faults else "the orchestrator restarted"
                    self._end(run, "lost", "", error)

    # ---- records ------------------------------------------------------------------------------
    def export_records(self, since):
        """The records of what this stand-in has run so far, in the export form."""
        now = time.time()
        def at(mono):
            return now - (time.monotonic() - mono)
        runs = [{"id": r["id"], "kind": "start", "state": r["state"], "created_at": at(r["born"]),
                 "started_at": at(r["born"]), "ended_at": at(r["ended"]) if "ended" in r else None,
                 "error": r["error"],
                 "telemetry": {"conversation_id": r["id"], "model": "mock", "cost_usd": 0.0,
                               "input_tokens": 1, "output_tokens": 1, "first_chunk_ms": 1, "tool_calls": 0}}
                for r in self.runs.values()]
        return {"product": self.name, "taken_at": now, "since": since, "runs": runs, "stops": [], "questions": []}
