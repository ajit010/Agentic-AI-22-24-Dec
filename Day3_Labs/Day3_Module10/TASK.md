# OPS-23 | Flag slow investigations

As an operations lead, I want to see whether each investigation exceeded its latency target even when the functional checks passed.

## Instructions for the coding assistant

Work only in the supplied starter project. First explain how Trace.finish, execute and evaluate produce metrics. Propose a plan and wait for review. After approval change only 11_evaluate.py, latency.py and test_latency.py. Use the Python standard library for the new code. Keep telemetry, guardrails, policies, cases and reference records unchanged. Do not access credentials, external services or production data. Do not push, deploy or merge.

- Use the elapsed_ms reading on the final trace event. This is the recorded duration of one investigation, including local MCP setup and teardown.
- Add classify(elapsed_ms, limit_ms=2000) in latency.py. Exactly at the limit is OK. Only a higher reading is SLOW. Label missing, negative, Boolean, string and non-finite readings UNKNOWN. Zero elapsed time is valid. Reject invalid and nonpositive limits with ValueError.
- Add --limit-ms to 11_evaluate.py. Reject invalid limits before starting the workflow. Keep functional PASS/FAIL and the existing exit codes independent of speed. Show each reading and label, count all three labels, and add latency and limit_ms to each JSON row while preserving existing fields.
- Use unittest with fixed timings. Include the equality boundary and the invalid values. Never measure the actual wall clock in a unit test.

## Evidence for review

Run the following from the modified project. Report actual outcomes, any skipped checks, the list of changed files and one remaining limitation. Stop for a human review.

```bash
python -m unittest -v test_latency
python 11_evaluate.py --case unhealthy --limit-ms 1
python 11_evaluate.py
python 11_evaluate.py --case healthy --regression
python 11_evaluate.py --limit-ms 0
```

The last two commands deliberately produce exit codes 1 and 2. A latency warning alone must leave a passing run successful. The 2,000 ms default is a classroom example.
