# Day 3, Module 8 | Evaluation and tracing

Open this folder in a terminal. Activate your Day 2 Python 3.12 environment or create one with `python -m venv .venv`. In PowerShell use `.venv\Scripts\Activate.ps1`, in Git Bash use `source .venv/Scripts/activate` and on Linux use `source .venv/bin/activate`. Run `python -m pip install -r requirements.txt` and `python -m pip check`. The MCP client starts the local server. All core activities run offline after installation.

## Lab 19 | Evaluate the workflow

1. Compare the healthy and unhealthy rows in cases.json. Predict the worker order, tools and final reason. Treat expected_records.json as a fixed reference.
2. Run each command below. Only the second command should return exit code 1. That is the expected regression detection.

```bash
python 11_evaluate.py
python 11_evaluate.py --regression
python 11_evaluate.py --case healthy
```

3. Compare results/baseline.json (8/8) with results/regression.json (7/8). Inspect the healthy case and find the extra history call. The flag disables the healthy shortcut for one run. The last command restores normal routing and should pass 1/1.
4. Add a ninth case. Duplicate the status object inside the cases.json list. Separate the objects with a comma. Rename the copy to budget. Replace its input with `{"ticket":"T-1024","budget":1}`, reason with `BUDGET_REACHED` and report with `T-1024 | OPEN | P1 | payment-api | PARTIAL - escalate`. Keep workers, calls and evidence unchanged. Save and rerun `python 11_evaluate.py`. Expect 9/9. Remove only the extra case to restore the baseline.

## Lab 20 | Trace one request at a time

```bash
python 12_trace.py --case unhealthy
python 12_trace.py --case healthy
python 12_trace.py --case outage
python 12_trace.py --case wrong-target
python 12_trace.py --case transient
```

Open the printed results file in VS Code. Each JSONL line is one event. Compare role, tool, target, duration_ms and the final reason. Record calls, retries and elapsed_ms for each run. The expected call counts are 3, 2, 1, 1 and 3. Only transient retries once. The lab injects a timeout before dispatch. The outage case simulates unavailability and escalates without retrying.

Optional live run with your own credentials. Copy .env.example to .env, set GOOGLE_API_KEY privately and choose an available tool-capable model in GEMINI_MODEL. Run `python 12_trace.py --case unhealthy --live`. Compare model events with tool calls. Missing usage appears as None or null. Live behaviour can vary. Omit --live to continue offline.

Keep keys and traces private. Use synthetic tickets only. If you see EXECUTION_ERROR check the local server file and interpreter. If you see a JSON parse error, restore cases.json from the ZIP. The latest report for a given test mode replaces its previous file. Each trace gets a new request ID.

Finish by recording one observation, its supporting event, a proposed improvement and the test you would run to verify it.
