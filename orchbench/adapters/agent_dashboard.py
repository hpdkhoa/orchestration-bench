"""Adapter for awesome-agent-dashboard (github.com/hpdkhoa/awesome-agent-dashboard).

Part 1 only: it reads the bridge's local database read-only and writes nothing. The live calls
are not written yet, so the live lines of this product are "not measured".
"""
from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone

from ..adapter import Adapter

RUN_ACTIONS = ("start", "message", "continue", "auto_continue", "chain", "step_check", "evidence", "fork")
STATE = {"done": "completed", "failed": "failed", "stopped": "stopped", "cancelled": "cancelled",
         "lost": "lost", "running": "running", "stopping": "running", "paused": "running",
         "new": "queued", "waiting": "queued"}
TEL = {"input_tokens": "inputTokens", "output_tokens": "outputTokens", "first_chunk_ms": "firstChunkMs",
       "tool_calls": "toolCalls"}


class AgentDashboardAdapter(Adapter):
    name = "awesome-agent-dashboard"

    def __init__(self, database: str = ""):
        self.database = database or os.path.join(os.path.expanduser("~"), ".awesome-agent-dashboard", "data.sqlite")

    def _rows(self, db, coll: str) -> list[dict]:
        return [json.loads(d) for (d,) in db.execute("select data from docs where coll=?", (coll,))]

    def export_records(self, since):
        db = sqlite3.connect("file:" + self.database.replace("\\", "/") + "?mode=ro", uri=True)
        try:
            commands, inbox = self._rows(db, "commands"), self._rows(db, "inbox")
        finally:
            db.close()
        new = lambda row: str(row.get("createdAt") or "")[:10] >= since
        runs, unknown = [], {}
        for c in commands:
            if c.get("action") not in RUN_ACTIONS or not new(c):
                continue
            state = STATE.get(c.get("status"))
            if state is None:
                unknown[str(c.get("status"))] = unknown.get(str(c.get("status")), 0) + 1
                continue
            tel = c.get("tel") or {}
            telemetry = {"conversation_id": c.get("sessionId") or None, "model": c.get("model") or None,
                         "cost_usd": c.get("costUsd"),
                         **{ours: tel.get(theirs) for ours, theirs in TEL.items()}}
            runs.append({"id": c["id"], "kind": c["action"] if c["action"] in ("start", "message") else "other",
                         "state": state, "created_at": c.get("createdAt"), "started_at": c.get("startedAt"),
                         "ended_at": c.get("endedAt"), "error": c.get("error") or "",
                         "wait_reason": c.get("waitReason") or "", "telemetry": telemetry})
        stops = [{"id": c["id"], "created_at": c.get("createdAt"), "target": c.get("target") or ""}
                 for c in commands if c.get("action") == "stop" and new(c)]
        questions = [{"id": i["id"], "kind": i["kind"], "created_at": i.get("createdAt"),
                      "answered_at": (i.get("answeredAt") or i.get("updatedAt") or i.get("createdAt")) if i.get("answer") else None,
                      "delivered_at": i.get("deliveredAt")}
                     for i in inbox if i.get("kind") in ("question", "approval") and new(i)]
        return {"product": self.name, "taken_at": datetime.now(timezone.utc).isoformat(), "since": since,
                "runs": runs, "stops": stops, "questions": questions,
                "notes": {"run_rows_with_a_state_the_adapter_does_not_know": unknown}}
