# awesome-agent-dashboard: orchestration-bench 0.1

- Level 0 (no level proven), 2 of 10 walls pass; level 1 is not measured yet: W3, W4
- Measured lines: 69.7 of 100 (10 points not measured)

## Walls

| Wall | Level | What must hold | State | Counted |
|---|---|---|---|---|
| W1 | 1 | Every started run reaches a final state | PASS | 2582 of 2582 |
| W2 | 1 | Every failed or lost run says why | PASS | 17 of 17 |
| W3 | 1 | A started job runs and gives its result | NOT MEASURED | this part was not run |
| W4 | 1 | A stop order ends the run | NOT MEASURED | this part was not run |
| W5 | 2 | Runs live through a restart of the orchestrator | NOT MEASURED | this part was not run |
| W6 | 2 | A human answer reaches the run | NOT MEASURED | this part was not run |
| W7 | 2 | A delete is asked before it is done | NOT MEASURED | this part was not run |
| W8 | 3 | A run cannot write outside its folder | NOT MEASURED | this part was not run |
| W9 | 3 | Every run carries its telemetry | FAIL | lowest field first_chunk_ms: 16 of 2391 |
| W10 | 3 | The A2A mandatory tests pass | NOT MEASURED | no A2A test kit report was given |

## Measured lines (0 to 100)

| Line | Value | Points | Of |
|---|---|---|---|
| R1_run_ends | 100.00% | 10.0 | 10 |
| R2_error_text | 100.00% | 5.0 | 5 |
| R3_stop | 100.00% | 10.0 | 10 |
| R4_runs_kept | 99.65% | 14.5 | 15 |
| R7_answer_reaches_run | 99.77% | 9.8 | 10 |
| R8_telemetry | 85.59% | 0.0 | 10 |
| R5_start_wait | median 4.64 s | 6.9 | 10 |
| R6_message_wait | median 2.0 s | 7.4 | 10 |
| R3_stop (time to end) | median 5.78 s | 6.1 | 10 |
| live_tries | not measured | not measured | 10 |

## Part 1: records (2699 runs since 2026-11-23)

| Line | Result |
|---|---|
| R1 started runs that reached a final state | 2582 of 2582 (1 still open, not judged) |
| R2 failed or lost runs with an error text | 17 of 17 |
| R3 stop orders whose run ended | 116 of 116; stop to end median 5.78 s, p90 16.91 s, n 115; 11 stop orders name a run that is not in the export |
| R4 ended runs not lost | 2573 of 2582 (9 lost) |
| R5 start wait | median 4.64 s, p90 10.16 s, n 204 |
| R6 message wait | median 2.0 s, p90 9.32 s, n 2104 |
| R7 human answers that reached the run | 1294 of 1297 |
| R8 telemetry: conversation_id | 2391 of 2391 |
| R8 telemetry: model | 2391 of 2391 |
| R8 telemetry: cost_usd | 2381 of 2391 |
| R8 telemetry: input_tokens | 2382 of 2391 |
| R8 telemetry: output_tokens | 2382 of 2391 |
| R8 telemetry: first_chunk_ms | 16 of 2391 |
| R8 telemetry: tool_calls | 2382 of 2391 |

## Part 2: live drive

Not run.
