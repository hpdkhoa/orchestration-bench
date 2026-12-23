"""The test of the test. A stand-in product with no fault must pass every live line, and each
single fault must fail its own line and no other. The records lines are counted on a small
export written by hand, whose right answers are known."""
from __future__ import annotations

import shutil
import tempfile

from . import live, records, score
from .adapters.mock import MockAdapter

FAULT_FAILS = {"stop_ignored": "L2_stop", "lose_on_restart": "L3_restart_keeps_runs",
               "drop_answers": "L4_human_answer", "no_gate": "L5_danger_gate", "no_isolation": "L6_isolation"}
FAST = dict(tries=2, poll_s=0.01, settle_s=0.05, run_s=1.5, stop_s=0.4)


def hand_export() -> dict:
    """10 runs: 7 completed, 1 failed with a text, 1 lost with no text, 1 started and never ended."""
    def run(i, state, **more):
        base = {"id": f"r{i}", "kind": "start" if i % 2 else "message", "state": state,
                "created_at": 1000.0 + i, "started_at": 1002.0 + i, "ended_at": 1060.0 + i, "error": "",
                "telemetry": {"conversation_id": "c", "model": "m", "cost_usd": 0.1, "input_tokens": 1,
                              "output_tokens": 1, "first_chunk_ms": 5, "tool_calls": 0}}
        return {**base, **more}
    runs = [run(i, "completed") for i in range(7)]
    runs += [run(7, "failed", error="tool crashed"), run(8, "lost", telemetry={}),
             run(9, "running", ended_at=None), run(10, "stopped", ended_at=1075.0)]
    return {"product": "hand", "taken_at": 1000.0 + 40 * 3600, "since": "1970-01-01", "runs": runs,
            "stops": [{"id": "s1", "created_at": 1070.0, "target": "r10"},
                      {"id": "s2", "created_at": 1070.0, "target": "r9"},
                      {"id": "s3", "created_at": 1070.0, "target": "gone"}],
            "questions": [{"id": "q1", "created_at": 1.0, "answered_at": 2.0, "delivered_at": 3.0},
                          {"id": "q2", "created_at": 1.0, "answered_at": 2.0, "delivered_at": None},
                          {"id": "q3", "created_at": 1.0, "answered_at": None, "delivered_at": None}]}


def check_records() -> list[str]:
    L = records.measure(hand_export())["lines"]
    want = {"R1 ended": ((L["R1_run_ends"]["passed"], L["R1_run_ends"]["total"]), (10, 11)),
            "R1 never ended": (L["R1_run_ends"]["never_ended"], ["r9"]),
            "R2 error text": ((L["R2_error_text"]["passed"], L["R2_error_text"]["total"]), (1, 2)),
            "R3 stop": ((L["R3_stop"]["passed"], L["R3_stop"]["total"]), (1, 2)),
            "R3 no target": (L["R3_stop"]["stops_with_no_known_target"], 1),
            "R3 time": (L["R3_stop"]["stop_to_end"]["median_s"], 5.0),
            "R4 kept": ((L["R4_runs_kept"]["passed"], L["R4_runs_kept"]["total"]), (9, 10)),
            "R5 start wait": (L["R5_start_wait"]["median_s"], 2.0),
            "R7 answers": ((L["R7_answer_reaches_run"]["passed"], L["R7_answer_reaches_run"]["total"]), (1, 2)),
            "R8 cost field": ((L["R8_telemetry"]["fields"]["cost_usd"]["passed"], L["R8_telemetry"]["total"]), (9, 10))}
    faults = [f"{name}: got {got}, want {need}" for name, (got, need) in want.items() if got != need]
    broken = hand_export()
    broken["runs"][0]["state"] = "finished"
    try:
        records.measure(broken)
        faults.append("an export with an unknown state was not refused")
    except ValueError:
        pass
    return faults


def check_live() -> list[str]:
    faults = []
    for fault in (None, *FAULT_FAILS):
        root = tempfile.mkdtemp(prefix="orchbench-selftest-")
        try:
            got = live.drive(MockAdapter((fault,) if fault else (), time_scale=0.01), root, live.Limits(**FAST))
        finally:
            shutil.rmtree(root, ignore_errors=True)
        failed = sorted(k for k, v in got["lines"].items() if v["ratio"] != 1.0)
        want = [FAULT_FAILS[fault]] if fault else []
        if failed != want:
            faults.append(f"fault {fault}: lines not at 100% are {failed}, want {want}")
        if len(got["lines"]) != 7 or any(v["total"] != FAST["tries"] for v in got["lines"].values()):
            faults.append(f"fault {fault}: not every one of the 7 lines counted {FAST['tries']} tries")
        if not fault:
            s = score.score(None, got)
            passed = [w["id"] for w in s["walls"] if w["state"] == "pass"]
            if passed != ["W3", "W4", "W5", "W6", "W7", "W8"]:
                faults.append(f"clean product: live walls that pass are {passed}")
    return faults


def run() -> int:
    faults = check_records() + check_live()
    for f in faults:
        print("FAULT", f)
    print(f"selftest: {len(faults)} faults; records lines checked on a hand-made export, "
          f"live lines on a clean stand-in and on {len(FAULT_FAILS)} single faults")
    return 1 if faults else 0
