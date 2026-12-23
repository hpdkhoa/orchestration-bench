"""The report a person reads: the level and walls first, then the number, then every line."""
from __future__ import annotations


def _spread(s: dict) -> str:
    return "not measured" if not s or s.get("median_s") is None else f"median {s['median_s']} s, p90 {s['p90_s']} s, n {s['n']}"


def _count(line: dict) -> str:
    return "not measured" if line.get("ratio") is None else f"{line['passed']} of {line['total']}"


def markdown(result: dict, records: dict | None, live: dict | None) -> str:
    out = [f"# {result.get('product')}: orchestration-bench {result.get('spec')}", "",
           f"- Level {result['level']} ({result['level_name']}), {result['walls_passed']} of {result['walls_total']} walls pass; {result['next_level']}",
           f"- Measured lines: {result['measured_points']} of 100"
           + (f" ({result['points_not_measured']} points not measured)" if result["points_not_measured"] else ""),
           "", "## Walls", "", "| Wall | Level | What must hold | State | Counted |", "|---|---|---|---|---|"]
    out += [f"| {w['id']} | {w['level']} | {w['name']} | {w['state'].upper()} | {w['note']} |" for w in result["walls"]]
    out += ["", "## Measured lines (0 to 100)", "", "| Line | Value | Points | Of |", "|---|---|---|---|"]
    out += [f"| {p['line']} | {p['value']} | {'not measured' if p['points'] is None else p['points']} | {p['of']} |"
            for p in result["points"]]
    if records:
        L = records["lines"]
        out += ["", f"## Part 1: records ({records['runs_read']} runs since {records.get('since')})", "",
                "| Line | Result |", "|---|---|",
                f"| R1 started runs that reached a final state | {_count(L['R1_run_ends'])} ({L['R1_run_ends']['still_open_not_judged']} still open, not judged) |",
                f"| R2 failed or lost runs with an error text | {_count(L['R2_error_text'])} |",
                f"| R3 stop orders whose run ended | {_count(L['R3_stop'])}; stop to end {_spread(L['R3_stop']['stop_to_end'])}; {L['R3_stop']['stops_with_no_known_target']} stop orders name a run that is not in the export |",
                f"| R4 ended runs not lost | {_count(L['R4_runs_kept'])} ({L['R4_runs_kept']['lost']} lost) |",
                f"| R5 start wait | {_spread(L['R5_start_wait'])} |",
                f"| R6 message wait | {_spread(L['R6_message_wait'])} |",
                f"| R7 human answers that reached the run | {_count(L['R7_answer_reaches_run'])} |"]
        out += [f"| R8 telemetry: {name} | {_count(v)} |" for name, v in L["R8_telemetry"]["fields"].items()]
    if live:
        out += ["", f"## Part 2: live drive ({live['runs_started']} runs started, {live['tries_per_line']} tries a line)", "",
                "| Line | Passed | Void | Median time |", "|---|---|---|---|"]
        for name, v in live["lines"].items():
            if not v.get("supported"):
                out.append(f"| {name} | not measured (the adapter does not support it) | | |")
            else:
                out.append(f"| {name} | {v['passed']} of {v['total']} | {v['void']} | {v['median_s'] if v['median_s'] is not None else ''} |")
    else:
        out += ["", "## Part 2: live drive", "", "Not run."]
    return "\n".join(out) + "\n"
