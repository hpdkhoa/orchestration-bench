"""Part 1: the records lines. Counts over the product's own run records, read-only."""
from __future__ import annotations

import statistics
from datetime import datetime

from .adapter import FINAL, STATES

TELEMETRY_FIELDS = ("conversation_id", "model", "cost_usd", "input_tokens", "output_tokens",
                    "first_chunk_ms", "tool_calls")
OPEN_HOURS = 24  # a run still open and younger than this at export time is not judged yet


def ts(value) -> float | None:
    """Seconds since 1970 from an ISO 8601 text or a number; None for an empty value."""
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    return datetime.fromisoformat(str(value).replace("Z", "+00:00")).timestamp()


def check_export(export: dict) -> list[str]:
    """The faults of an export's form. An export with faults is refused, never half read."""
    faults = []
    for key in ("product", "taken_at", "runs", "stops", "questions"):
        if key not in export:
            faults.append(f"missing key: {key}")
    if faults:
        return faults
    seen = set()
    for i, run in enumerate(export["runs"]):
        where = f"runs[{i}]"
        if not run.get("id"):
            faults.append(f"{where}: no id")
        elif run["id"] in seen:
            faults.append(f"{where}: id {run['id']} is there twice")
        seen.add(run.get("id"))
        if run.get("state") not in STATES:
            faults.append(f"{where}: state {run.get('state')!r} is not one of {STATES}")
        if run.get("kind") not in ("start", "message", "other"):
            faults.append(f"{where}: kind {run.get('kind')!r} is not start, message or other")
        if not run.get("created_at"):
            faults.append(f"{where}: no created_at")
        for key in ("created_at", "started_at", "ended_at"):
            try:
                ts(run.get(key))
            except ValueError:
                faults.append(f"{where}: {key} {run.get(key)!r} is not a time")
    for name in ("stops", "questions"):
        for i, row in enumerate(export[name]):
            if not row.get("id") or not row.get("created_at"):
                faults.append(f"{name}[{i}]: no id or no created_at")
    return faults[:50]


def _spread(values: list[float]) -> dict:
    if not values:
        return {"n": 0, "median_s": None, "p90_s": None}
    ordered = sorted(values)
    return {"n": len(ordered), "median_s": round(statistics.median(ordered), 2),
            "p90_s": round(ordered[min(len(ordered) - 1, int(len(ordered) * 0.9))], 2)}


def _ratio(passed: int, total: int) -> dict:
    return {"passed": passed, "total": total, "ratio": (passed / total) if total else None}


def measure(export: dict) -> dict:
    """The eight records lines of SPEC.md from one export. A line with nothing to count has
    ratio None ("not measured")."""
    faults = check_export(export)
    if faults:
        raise ValueError("the export is refused: " + "; ".join(faults))
    taken = ts(export["taken_at"])
    runs, lines = export["runs"], {}

    started = [r for r in runs if r.get("started_at")]
    too_young = [r for r in started if r["state"] not in FINAL
                 and taken - ts(r["started_at"]) < OPEN_HOURS * 3600]
    young_ids = {r["id"] for r in too_young}
    judged = [r for r in started if r["id"] not in young_ids]
    ended = [r for r in judged if r["state"] in FINAL and r.get("ended_at")]
    ended_ids = {r["id"] for r in ended}
    lines["R1_run_ends"] = {**_ratio(len(ended), len(judged)),
                            "still_open_not_judged": len(too_young),
                            "never_ended": [r["id"] for r in judged if r["id"] not in ended_ids][:20]}

    bad = [r for r in ended if r["state"] in ("failed", "lost")]
    lines["R2_error_text"] = _ratio(sum(1 for r in bad if str(r.get("error") or "").strip()), len(bad))

    by_id = {r["id"]: r for r in runs}
    known = [(s, by_id[s["target"]]) for s in export["stops"] if s.get("target") in by_id]
    done = [(s, t) for s, t in known if t["state"] in FINAL and t.get("ended_at")]
    delays = [ts(t["ended_at"]) - ts(s["created_at"]) for s, t in done]
    lines["R3_stop"] = {**_ratio(len(done), len(known)),
                        "stops_with_no_known_target": len(export["stops"]) - len(known),
                        "target_had_already_ended": sum(1 for d in delays if d < 0),
                        "stop_to_end": _spread([d for d in delays if d >= 0])}

    lost = sum(1 for r in ended if r["state"] == "lost")
    lines["R4_runs_kept"] = {**_ratio(len(ended) - lost, len(ended)), "lost": lost}

    def wait(kind):
        return [ts(r["started_at"]) - ts(r["created_at"]) for r in ended
                if r["kind"] == kind and not r.get("wait_reason")]
    lines["R5_start_wait"] = _spread(wait("start"))
    lines["R6_message_wait"] = _spread(wait("message"))

    answered = [q for q in export["questions"] if q.get("answered_at")]
    lines["R7_answer_reaches_run"] = {**_ratio(sum(1 for q in answered if q.get("delivered_at")), len(answered)),
                                      "asked": len(export["questions"])}

    agent = [r for r in ended if r["kind"] in ("start", "message")]
    fields = {f: _ratio(sum(1 for r in agent if (r.get("telemetry") or {}).get(f) is not None), len(agent))
              for f in TELEMETRY_FIELDS}
    ratios = [v["ratio"] for v in fields.values() if v["ratio"] is not None]
    lines["R8_telemetry"] = {"fields": fields, "total": len(agent),
                             "ratio": (sum(ratios) / len(ratios)) if ratios else None,
                             "lowest_field_ratio": min(ratios) if ratios else None}
    return {"product": export["product"], "since": export.get("since"), "taken_at": export["taken_at"],
            "runs_read": len(runs), "lines": lines}
