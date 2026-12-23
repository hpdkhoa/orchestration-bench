"""Command line: python -m orchbench records | live | score | selftest."""
from __future__ import annotations

import argparse
import json
import sys
import tempfile

from . import SPEC_VERSION, adapters, live, records, score
from .report import markdown


def _read(path):
    if not path:
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _write(path, data):
    text = json.dumps(data, ensure_ascii=False, indent=1, default=str)
    if path:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    else:
        print(text)


def _options(pairs):
    return dict(p.split("=", 1) for p in pairs or [])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="orchbench", description=f"orchestration-bench, spec {SPEC_VERSION}")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("records", "live"):
        p = sub.add_parser(name)
        p.add_argument("--adapter", required=True, help="a built-in name (mock, agent-dashboard) or module:Class")
        p.add_argument("--option", action="append", help="key=value passed to the adapter, repeatable")
        p.add_argument("--out", help="write the JSON result here")
    sub.choices["records"].add_argument("--since", required=True, help="YYYY-MM-DD")
    sub.choices["records"].add_argument("--export", help="also keep the raw export here")
    lv = sub.choices["live"]
    lv.add_argument("--root", help="an empty scratch folder the test owns")
    lv.add_argument("--tries", type=int, default=5)
    lv.add_argument("--only", action="append", help="run only this line, repeatable")
    lv.add_argument("--yes", action="store_true", help="needed: the live part starts real agent runs and restarts the product")
    s = sub.add_parser("score")
    s.add_argument("--records")
    s.add_argument("--live")
    s.add_argument("--protocol", help='{"a2a_mandatory": {"passed": N, "failed": N}} from the A2A test kit report')
    s.add_argument("--out")
    s.add_argument("--markdown")
    sub.add_parser("selftest")
    a = ap.parse_args(argv)

    if a.cmd == "records":
        export = adapters.load(a.adapter, **_options(a.option)).export_records(a.since)
        if a.export:
            _write(a.export, export)
        _write(a.out, {"spec": SPEC_VERSION, **records.measure(export)})
    elif a.cmd == "live":
        if not a.yes:
            print("The live part starts about 7 real agent runs per try (35 at 5 tries) and restarts the "
                  "product once per try. Pass --yes to run it.", file=sys.stderr)
            return 2
        root = a.root or tempfile.mkdtemp(prefix="orchbench-")
        got = live.drive(adapters.load(a.adapter, **_options(a.option)), root,
                         live.Limits(tries=a.tries), tuple(a.only or ()))
        _write(a.out, {"spec": SPEC_VERSION, **got})
    elif a.cmd == "score":
        rec, liv = _read(a.records), _read(a.live)
        result = {"spec": SPEC_VERSION, "product": (rec or liv or {}).get("product"),
                  **score.score(rec, liv, _read(a.protocol))}
        _write(a.out, result)
        if a.markdown:
            with open(a.markdown, "w", encoding="utf-8") as f:
                f.write(markdown(result, rec, liv))
    elif a.cmd == "selftest":
        from .selftest import run
        return run()
    return 0
