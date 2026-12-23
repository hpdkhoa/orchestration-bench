# orchestration-bench

A test that scores an agent orchestration layer: the program that starts agent runs, stops them, carries human answers and keeps the records.

It scores the layer, not the agent. Every job in the test is trivial for any agent.

- The standard is [SPEC.md](SPEC.md), version 0.1.
- The code in `orchbench/` is the reference runner. It needs Python 3.10 or newer and no other package.

## What a score looks like

```
awesome-agent-dashboard: orchestration-bench 0.1
- Level 0 (no level proven), 2 of 10 walls pass; level 1 is not measured yet: W3, W4
- Measured lines: 69.7 of 100 (10 points not measured)
```

- **Walls and level.** Ten walls, each pass, fail or not measured. A wall is never averaged. The level (0 to 3) is the highest level whose walls all pass.
- **The number.** 0 to 100, from counted and timed lines only. No wall is inside it.

The first result is in [results/](results/): the records part of awesome-agent-dashboard on 2026-12-23. Its live part has not run yet, so its level stops at the first wall that is not measured.

## The two parts

| Part | What it does | Cost |
|---|---|---|
| Records | Counts eight lines over the product's own run records | Nothing. Read-only. |
| Live drive | Starts fixed jobs on the product and watches from outside: start, message, stop, restart, human answer, delete gate, write outside the folder | 7 agent runs for each try (35 at 5 tries) and one restart of the product for each try |

## Run it

```
python -m orchbench selftest

python -m orchbench records --adapter agent-dashboard --since 2026-11-23 --out records.json
python -m orchbench live    --adapter your_module:YourAdapter --yes --out live.json
python -m orchbench score   --records records.json --live live.json --out score.json --markdown score.md
```

- `selftest` proves the test itself. A stand-in product with no fault must pass every live line. Each single fault (a stop that is ignored, runs lost at a restart, a dropped answer, no delete gate, no isolation) must fail its own line and no other.
- `live` needs `--yes` because it starts real agent runs and restarts the product. Run it on a test install.

## Score your own product

Write one class with the calls of [orchbench/adapter.py](orchbench/adapter.py):

| Call | Part |
|---|---|
| `export_records(since)` | Records |
| `start`, `message`, `stop`, `answer`, `restart` | Live drive, the five actions |
| `status`, `questions` | Live drive, the two reads |

A call your product cannot serve raises `NotSupported`. Its lines are then "not measured", and a wall that is not measured does not pass.

Two adapters ship with the test:

- `mock`: the stand-in product of the self test ([orchbench/adapters/mock.py](orchbench/adapters/mock.py)). Start from it.
- `agent-dashboard`: awesome-agent-dashboard, records part only.

## Limits

- Part 1 reads records the product wrote itself. It shows behaviour over many real runs and is not proof. Part 2 is the proof.
- Version 0.1 does not measure the agent's quality, cost for each task, many runs at once, network limits or the product's screens.
- The walls, limits and weights of version 0.1 are the authors' judgement. Open an issue to change one. A result always names the spec version it was scored with.

## Licence

- The code and the results are under [Apache-2.0](LICENSE).
- The standard, [SPEC.md](SPEC.md), is under [CC BY 4.0](LICENSE-SPEC): quote it, reuse it and build on it, with credit to orchestration-bench.
