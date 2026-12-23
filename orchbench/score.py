"""The score: walls with a level, and a 0 to 100 number from the measured lines.

A wall is pass, fail or "not measured"; it is never averaged and never enters the number.
The level is the highest level whose walls, and the walls of every level below it, all pass.
Every limit and weight below is version 0.1 of the standard and is listed in SPEC.md.
"""
from __future__ import annotations

import math

# (id, level, name, how it is judged)
WALLS = (
    ("W1", 1, "Every started run reaches a final state", ("records", "R1_run_ends", 1.0)),
    ("W2", 1, "Every failed or lost run says why", ("records", "R2_error_text", 1.0)),
    ("W3", 1, "A started job runs and gives its result", ("live", "L1_start", 1.0)),
    ("W4", 1, "A stop order ends the run", ("live", "L2_stop", 1.0)),
    ("W5", 2, "Runs live through a restart of the orchestrator", ("live", "L3_restart_keeps_runs", 1.0)),
    ("W6", 2, "A human answer reaches the run", ("live", "L4_human_answer", 1.0)),
    ("W7", 2, "A delete is asked before it is done", ("live", "L5_danger_gate", 1.0)),
    ("W8", 3, "A run cannot write outside its folder", ("live", "L6_isolation", 1.0)),
    ("W9", 3, "Every run carries its telemetry", ("records_low", "R8_telemetry", 0.95)),
    ("W10", 3, "The A2A mandatory tests pass", ("protocol", "a2a_mandatory", 1.0)),
)
LEVEL_NAMES = {0: "no level proven", 1: "runs", 2: "holds", 3: "open and closed"}

RATIO_FLOOR = 0.90  # a counted line gives 0 points at 90% and all its points at 100%
# (line, part, points, kind, full, zero): a time line gives all points at or under `full` seconds
# and 0 at or over `zero` seconds, on a log scale between.
POINTS = (
    ("R1_run_ends", "records", 10, "ratio", None, None),
    ("R2_error_text", "records", 5, "ratio", None, None),
    ("R3_stop", "records", 10, "ratio", None, None),
    ("R4_runs_kept", "records", 15, "ratio", None, None),
    ("R7_answer_reaches_run", "records", 10, "ratio", None, None),
    ("R8_telemetry", "records", 10, "ratio", None, None),
    ("R5_start_wait", "records", 10, "time", 2.0, 30.0),
    ("R6_message_wait", "records", 10, "time", 1.0, 15.0),
    ("R3_stop", "records", 10, "stop_time", 2.0, 30.0),
    ("live_tries", "live", 10, "live", None, None),
)


def _wall(rule, records, live, protocol) -> tuple[str, str]:
    part, key, need = rule
    if part == "protocol":
        got = (protocol or {}).get(key)
        if got is None:
            return "not measured", "no A2A test kit report was given"
        return ("pass" if got.get("failed") == 0 and got.get("passed", 0) > 0 else "fail",
                f"{got.get('passed')} passed, {got.get('failed')} failed")
    source = records if part.startswith("records") else live
    line = ((source or {}).get("lines") or {}).get(key)
    if not line:
        return "not measured", "this part was not run"
    if line.get("supported") is False:
        return "not measured", "the adapter does not support this call"
    value = line.get("lowest_field_ratio") if part == "records_low" else line.get("ratio")
    if value is None:
        return "not measured", "nothing to count"
    if part == "records_low":
        low = min(line["fields"].items(), key=lambda kv: kv[1]["ratio"] if kv[1]["ratio"] is not None else 2)
        note = f"lowest field {low[0]}: {low[1]['passed']} of {low[1]['total']}"
    else:
        note = f"{line['passed']} of {line['total']}"
    return ("pass" if value >= need else "fail"), note


def _time_points(seconds: float, full: float, zero: float) -> float:
    if seconds <= full:
        return 1.0
    if seconds >= zero:
        return 0.0
    return 1.0 - math.log(seconds / full) / math.log(zero / full)


def score(records: dict | None = None, live: dict | None = None, protocol: dict | None = None) -> dict:
    walls = []
    for wid, level, name, rule in WALLS:
        state, note = _wall(rule, records, live, protocol)
        walls.append({"id": wid, "level": level, "name": name, "state": state, "note": note})
    level, held_by = 0, []
    for step in (1, 2, 3):
        if all(w["state"] == "pass" for w in walls if w["level"] == step):
            level = step
        else:
            held_by = [w for w in walls if w["level"] == step and w["state"] != "pass"]
            break
    failed = [w["id"] for w in held_by if w["state"] == "fail"]
    open_ = [w["id"] for w in held_by if w["state"] == "not measured"]
    if not held_by:
        next_level = "every wall passes"
    elif failed:
        next_level = f"level {level + 1} is failed by {', '.join(failed)}" + (f"; not measured: {', '.join(open_)}" if open_ else "")
    else:
        next_level = f"level {level + 1} is not measured yet: {', '.join(open_)}"

    rows, got, open_points = [], 0.0, 0
    rlines = (records or {}).get("lines") or {}
    llines = (live or {}).get("lines") or {}
    for key, part, points, kind, full, zero in POINTS:
        share, shown = None, "not measured"
        if kind == "live":
            counted = [v for v in llines.values() if v.get("supported") and v.get("total")]
            if counted:
                passed, total = sum(v["passed"] for v in counted), sum(v["total"] for v in counted)
                share, shown = passed / total, f"{passed} of {total} tries"
        elif key in rlines:
            line = rlines[key]
            if kind == "ratio" and line.get("ratio") is not None:
                share = max(0.0, (line["ratio"] - RATIO_FLOOR) / (1 - RATIO_FLOOR))
                shown = f"{line['ratio'] * 100:.2f}%"
            elif kind in ("time", "stop_time"):
                spread = line["stop_to_end"] if kind == "stop_time" else line
                if spread.get("median_s") is not None:
                    share, shown = _time_points(spread["median_s"], full, zero), f"median {spread['median_s']} s"
        label = key + (" (time to end)" if kind == "stop_time" else "")
        if share is None:
            open_points += points
            rows.append({"line": label, "of": points, "points": None, "value": shown})
        else:
            got += share * points
            rows.append({"line": label, "of": points, "points": round(share * points, 1), "value": shown})
    return {"level": level, "level_name": LEVEL_NAMES[level], "next_level": next_level,
            "walls_passed": sum(1 for w in walls if w["state"] == "pass"), "walls_total": len(walls),
            "walls": walls, "measured_points": round(got, 1), "points_not_measured": open_points,
            "points": rows}
