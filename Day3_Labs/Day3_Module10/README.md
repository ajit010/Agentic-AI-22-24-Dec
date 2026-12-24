# Day 3, Module 10 | AI-assisted engineering

Use the Module 9 Python 3.12 environment. Open this extracted folder in a terminal. If required, create a virtual environment using python -m venv .venv, activate it and run python -m pip install -r starter/requirements.txt. No new runtime dependency is required.

The starter and reviewed folders are independent copies. Only three files differ. Use starter for the coding exercise and reviewed for the tested solution. Keep results, .env and local databases private. This module runs on synthetic data.

## Lab 23 | 20 minutes

1. Run the baseline from the extracted folder.

```bash
python starter/11_evaluate.py --case unhealthy
```

2. Open starter in VS Code. In Copilot Ask, attach telemetry.py, assessment.py and 11_evaluate.py. Ask which value measures the full investigation and why individual tool durations are insufficient. If an approved text assistant is available instead, share only the relevant synthetic code fragments and the task.
3. Read TASK.md. Ask for a plan, then a candidate function and tests. Check the changes before executing anything. If no assistant is available, inspect review.patch as the proposed change. Lines starting with + are additions and lines starting with - are removals.
4. Use the commands below from inside reviewed, or from starter if you completed the implementation there.

```bash
python -m unittest -v test_latency
python 11_evaluate.py --case unhealthy --limit-ms 1
python 11_evaluate.py
```

5. Open results/baseline-unhealthy.json. Compare status, latency, limit_ms and metrics.elapsed_ms. Confirm the full baseline still passes eight cases. Times vary by machine.
6. Change the comparison in latency.py from > to >=. Run python -m unittest -v test_latency.LatencyTests.test_boundary. Observe the failure. Restore >, save and rerun all seven reference tests.

## Lab 24 | 12 minutes

Use TASK.md for a Devin-style task review. Live platform use requires an approved account and repository. The supplied patch is a local exercise, not a transcript of a Devin session.

1. Use the task as the issue. Agree on the change scope and inspect review.patch. Verify no guardrail, credential or reference dataset changes.
2. Optional Git replay from a fresh, unmodified starter directory, outside another Git repository. Skip if you already edited starter. You can instead use the ready-to-run reviewed folder.

```bash
git apply --stat ../review.patch
git apply --check ../review.patch
git apply ../review.patch
python -m unittest -v test_latency
```

3. From a working implementation run the two negative tests.

```bash
python 11_evaluate.py --case healthy --regression
python 11_evaluate.py --limit-ms 0
```

The first command deliberately adds an unnecessary history call. With the Module 9 schema, the empty orders-api history record lacks the issue field, so INVALID_RECORD may appear. Inspect expected and actual tools. The second rejects the limit before investigating. Neither command should succeed.

4. Write a review decision using the template in REVIEW.md. Keep the working implementation for the next lab. If a patch does not apply, use reviewed. Avoid overwriting earlier work.

A 1 ms threshold is only for demonstration. A single measurement is not a production service-level objective.
