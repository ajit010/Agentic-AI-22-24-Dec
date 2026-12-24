# Day 3 | Testing and operating an IT assistant

Investigate T-1024, a payment incident. Compare T-1025, a healthy orders service. Both use synthetic records. The core labs use scripted decisions with real local LangGraph and MCP calls. All restarts are simulations. You can complete the exercises without GCP, Gemini, a coding assistant or Docker.

## Set up once

Extract Day3_Labs.zip. Open the Day3_Labs folder in VS Code. Each module is a working version of the same project. Keep the folders separate. Run commands one at a time and wait for each result. You need internet for the initial package installation.

| Slides | Labs | Working folder | What to keep |
|---|---|---|---|
| 3–14 | 19–20 | Day3_Module8 | Baseline and one trace |
| 15–25 | 21–22 | Day3_Module9 | Blocked claim and decision |
| 26–35 | 23–24 | Day3_Module10 | Code review |
| 36–49 | 25–27 | Day3_Module11 | API and latency results |
| 50–60 | 28 | Day3_Module12 | Incident handoff |

Use Python 3.12. Reuse a compatible environment or run `python -m venv .venv` from Day3_Labs. Activate it from that folder in each terminal.

- PowerShell on Windows — `.\.venv\Scripts\Activate.ps1`
- Git Bash on Windows — `source .venv/Scripts/activate`
- Linux or macOS — `source .venv/bin/activate`

The Module 11 requirements include the dependencies for the earlier labs.

```bash
python --version
python -m pip install -r Day3_Module11/requirements.txt
python -m pip check
cd Day3_Module8
```

Keep credentials, databases and raw traces private. Leave expected_records.json unchanged. Each module README contains additional troubleshooting steps.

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

## Module 9 — Guardrails and approval

Run `cd ../Day3_Module9` from Module 8. Allow 28 minutes per lab.

## Lab 21 | Check what enters and leaves the workflow

Run each command separately. Find the first boundary that accepts or blocks it.

```bash
python 13_guardrails.py --case valid
python 13_guardrails.py --case missing
python 13_guardrails.py --case malformed
python 13_guardrails.py --case restricted
python 13_guardrails.py --case no-app
python 13_guardrails.py --case note
python 13_guardrails.py --case privacy
python 13_guardrails.py --case bad-output
python 13_guardrails.py --case wrong-cpu
python 13_guardrails.py --case false-cause
```

1. Expect RELEASE for valid, CLARIFY for missing and INPUT_BLOCKED for malformed and restricted. Missing application context stops after one ticket call.
2. In team.py find the note fixture. In guardrails.py inspect project(). Confirm that only the approved ticket fields survive and the ticket remains OPEN. Verify that the privacy case prints [REDACTED]. Search the corresponding results/*.jsonl files for the synthetic email and note. Neither should appear.
3. Find Answer and validate_answer(). A text CPU fails the schema. CPU 35 and a confirmed cause have valid types but lack evidence for this ticket.
4. In 13_guardrails.py change the wrong-cpu fixture from 35 to 96. Rerun that case. Expect RELEASE. Restore 35. This experiment uses a deterministic candidate and the ticket evidence as the reference.

## Lab 22 | Separate reading, requesting and approving

Use a fresh extraction or replace A, B, C and D with unused IDs. Keep each ID consistent through that request. The CLI simulates one identity per role. It does not authenticate the person at the keyboard. SQLite stores the decision. No service restarts.

```bash
python 14_policy.py read --role viewer
python 14_policy.py request --role viewer --id A
python 14_policy.py delete --role approver
python 14_policy.py request --role operator --id A
python 14_policy.py review --role approver --id A
python 14_policy.py approve --role operator --id A --confirm payment-api
python 14_policy.py approve --role approver --id A --confirm orders-api
python 14_policy.py approve --role approver --id A --confirm payment-api
python 14_policy.py approve --role approver --id A --confirm payment-api
```

Check the two denials before the operator request. After PENDING the operator cannot approve. The wrong target gives CONFIRM_TARGET. Correct approval records SIMULATED_RESTART once. Replay gives ALREADY_DECIDED.

```bash
python 14_policy.py request --role operator --id B
python 14_policy.py reject --role approver --id B
python 14_policy.py request --role approver --id C
python 14_policy.py approve --role approver --id C --confirm payment-api
python 14_policy.py request --role operator --id H --ticket T-1025
```

Expect REJECTED, SELF_APPROVAL_BLOCKED and NO_ACTION. C remains pending in this exercise because only one simulated approver exists.

### Optional stale evidence exercise

Run `python 14_policy.py request --role operator --id D`. Change payment-api CPU in data.json from 96 to 10 and save. Run `python 14_policy.py approve --role approver --id D --confirm payment-api`. Verify STALE_OR_UNAVAILABLE and restore 96. Leave expected_records.json unchanged.

### Failures and limits

```bash
python 14_policy.py read --role viewer --case wrong-target
python 14_policy.py read --role viewer --case outage
python 14_policy.py read --role viewer --case model-down
python 14_policy.py read --role viewer --case budget
python 14_policy.py request --role operator --id E --case outage
python 14_policy.py burst --role viewer
python 11_evaluate.py
```

Expect SCOPE_BLOCKED, HEALTH_UNAVAILABLE, PLANNER_FAILED, BUDGET_REACHED and ESCALATE. The isolated burst exercise admits two slots per role in 60 seconds and blocks the third. Wait 60 seconds before repeating it. Other commands do not consume these slots. The Module 8 regression suite should finish at 8/8 after you restore data.json.

Keep policy.sqlite, results and any .env private. Delete disposable local copies after review according to your training policy. If an ID already exists, use a new one. If imports fail, check the active interpreter. If the server fails, verify 06_mcp_server.py and connection.py are in this folder.

## Module 10 — AI-assisted engineering

Run `cd ../Day3_Module10`. Use starter for your edits and reviewed for the supplied solution. Start in the module folder.

## Lab 23 | Add latency checks (20 minutes)

1. Run the baseline from the extracted folder.

```bash
python starter/11_evaluate.py --case unhealthy
```

2. Open starter in VS Code. In Copilot Ask, attach telemetry.py, assessment.py and 11_evaluate.py. Ask which value measures the full investigation and why individual tool durations are insufficient. If an approved text assistant is available instead, share only the relevant synthetic code fragments and the task.
3. Read TASK.md. Ask for a plan, then a candidate function and tests. Check the changes before executing anything. If no assistant is available, inspect review.patch as the proposed change. Lines starting with + are additions and lines starting with - are removals.
4. From Day3_Module10, run `cd reviewed` to test the reference solution or `cd starter` to test your completed implementation. Then run the following commands.

```bash
python -m unittest -v test_latency
python 11_evaluate.py --case unhealthy --limit-ms 1
python 11_evaluate.py
```

5. Open results/baseline-unhealthy.json. Compare status, latency, limit_ms and metrics.elapsed_ms. Confirm the full baseline still passes eight cases. Times vary by machine.
6. Change the comparison in latency.py from > to >=. Run python -m unittest -v test_latency.LatencyTests.test_boundary. Observe the failure. Restore >, save and rerun all seven reference tests.

## Lab 24 | Review the patch (12 minutes)

Return to Day3_Module10 with `cd ..`. Use TASK.md for a Devin-style task review. Live platform use requires an approved account and repository. The supplied patch is a local exercise, not a transcript of a Devin session.

1. Use the task as the issue. Agree on the change scope and inspect review.patch. Verify no guardrail, credential or reference dataset changes.
2. Optional Git replay. Run `cd starter` only for a fresh, unmodified starter directory, outside another Git repository. Skip if you already edited starter. You can instead use the ready-to-run reviewed folder.

```bash
git apply --stat ../review.patch
git apply --check ../review.patch
git apply ../review.patch
python -m unittest -v test_latency
```

3. If you skipped replay, use `cd reviewed` from Day3_Module10. From the working implementation run the two negative tests.

```bash
python 11_evaluate.py --case healthy --regression
python 11_evaluate.py --limit-ms 0
```

The first command deliberately adds an unnecessary history call. With the Module 9 schema, the empty orders-api history record lacks the issue field, so INVALID_RECORD may appear. Inspect expected and actual tools. The second rejects the limit before investigating. Neither command should succeed.

4. Write a review decision using the template in REVIEW.md. Keep the working implementation for the next lab. If a patch does not apply, use reviewed. Avoid overwriting earlier work.

A 1 ms threshold is only for demonstration. A single measurement is not a production service-level objective.

## Module 11 — API deployment and operations

Open two terminals at Day3_Labs. In both, activate the environment and run `cd Day3_Module11`. Use terminal 1 for Uvicorn and terminal 2 for the client. Keep the service on loopback.

## Lab 25 | Run the service locally (30 min)

In terminal 1 run these commands.

```bash
python 15_setup.py
python -m uvicorn api:app --host 127.0.0.1 --port 8000 --loop asyncio
```

1. Open http://127.0.0.1:8000/health and http://127.0.0.1:8000/docs. The browser may need internet for Swagger UI assets. If unavailable, continue with the automated client in Lab 27.
2. The setup command creates lab.env without overwriting it. Keep it off the projector. Select Authorize in Swagger and paste the value of OPERATOR_KEY without quotes or the variable name. Keep the file private and use only disposable lab keys.
3. Expand POST /investigate, select Try it out, replace the example and select Execute.

```json
{"ticket_id":"T-1024","goal":"investigate"}
```

Expect HTTP 200, COMPLETE, three calls and facts showing HTTP 503 and CPU 96. Copy request_id into GET /requests/{request_id}. Compare the record with results/<request_id>.jsonl.

4. Repeat with T-1025 (two calls), T-9999 (404) and ABC (422). Try goal status on T-1024. Expect one call and null facts because there is no health reading.
5. Submit this request and copy its NEW request_id.

```json
{"ticket_id":"T-1024","goal":"restart"}
```

Expect 202 PENDING. Review the pending record with GET /requests/{request_id}. In POST /approval replace the placeholder with the actual 32-character ID.

```json
{"request_id":"REPLACE_WITH_PENDING_ID","decision":"approve","application":"payment-api"}
```

6. With the operator key expect 403. In Authorize log out the operator, enter APPROVER_KEY's value and authorize again. Try orders-api for 409, then payment-api for SIMULATED_RESTART. Repeat to see 409. Log out after the exercise. For rejection submit a fresh request as operator and use reject as approver.
7. Review the terminal logs. The initial reason and elapsed_ms describe the investigation, while status reflects the latest decision. review_trace identifies the recheck performed on approval.

## Lab 26 | Container packaging (25 min)

Everyone inspects Dockerfile and .dockerignore. Identify the dependency layer, application files, writable results directory, non-root user, startup command and health check. Identify which files must stay outside the image. The trainer runs the VM demonstration in TRAINER_VM.md. Trainees without Docker continue using terminal 1.

## Lab 27 | Functional tests and operations (17 min)

In a second terminal with the same environment and working folder run the following against the local service.

```bash
python 16_check_api.py
python -m unittest -v test_latency
python 11_evaluate.py
```

Expect 20 HTTP checks, seven unit tests and eight passing workflow cases. HTTP checks include expected failures. The checker reads the same keys as the server and creates fresh request IDs on each run. It only connects to loopback.

Change LIMIT_MS in lab.env to 1, restart Uvicorn and repeat the T-1024 investigation. Expect COMPLETE and SLOW. Restore 2000 and restart. An existing environment variable takes precedence over lab.env.

Optional failure drill in a local disposable copy only. While the server runs without reload, temporarily rename 06_mcp_server.py to 06_mcp_server.off in VS Code. Repeat T-1024 and observe HTTP 503 with ESCALATE. GET /health still returns 200 because it checks process liveness. Restore the original filename immediately and repeat the normal request.

Stop Uvicorn with Ctrl+C. The results directory retains SQLite records and traces. Keep lab.env and results private and remove disposable data after review. No real incident system, external model or monitoring dashboard is connected.


## Module 12 — Lab 28 | Enterprise IT operations assistant

Stop Uvicorn. In both terminals run `cd ../Day3_Module12`. Allow 12 minutes for the scenario and architecture discussion, then 48 minutes for the activities.

## A. Prepare and design (10 minutes)

1. Check that both terminals use the Module 12 folder and the same environment. The client reads local traces, so a previous server will give misleading results.
2. Draw the request path. Identify who plans, who chooses a worker, which tool each worker can use, where evidence is saved and who can approve a change. Predict the number of MCP calls for the two tickets.
3. In terminal 1 run the following and leave the server running.

```bash
python 15_setup.py
python -m uvicorn api:app --host 127.0.0.1 --port 8000 --loop asyncio
```

4. Open http://127.0.0.1:8000/health. Confirm model_mode is scripted. Terminal 2 runs all remaining commands. The CLI loads two simulated role keys privately. It sends real HTTP requests to the local API. Keep lab.env private.
5. If approved model access is available, use a private .env file based on .env.example. Set GOOGLE_API_KEY and an available tool-capable GEMINI_MODEL. Run `python 12_trace.py --case unhealthy --live` once. Compare the model events with the calls in the offline path. This command uses the same investigation workflow directly. It does not change the API mode. Without access, use `python 12_trace.py --case unhealthy` and record that the decisions were scripted.

## B. Execute and extend the investigation (15 minutes)

```bash
python 17_capstone.py investigate
```

Expect 422 for missing input and the unsupported delete goal. Then expect 200 for T-1024 and T-1025. Inspect results/capstone.md and one matching results/<trace_id>.jsonl file. Trace the plan, delegate events, MCP calls, results and end reason. Explain why an API 200 can contain a service HTTP 503.

**Your change.** Add a check for a restart request against a healthy service. In 17_capstone.py find the final return statement of investigate(). Replace that one line with the following block at the same indentation level. Save. The API code does not change.

```python
    healthy_change = api("/investigate", 200, {"ticket_id": "T-1025", "goal": "restart"})
    require(healthy_change["status"] == "NO_ACTION", "Healthy service should not enter approval")
    third = trace_check(healthy_change["request_id"], 2, "HEALTHY_SKIP_HISTORY")
    return [first, second, third], "Missing input and delete returned 422. Payment cause remains unconfirmed."
```

Rerun `python 17_capstone.py investigate`. Find NO_ACTION and the extra two-call trace. The health rule prevented creation of a pending change.

## C. Fail safely and review a change (15 minutes)

1. Open data.json. Under health only, rename the key payment-api to payment-api-offline. Keep the ticket application, history and expected_records.json unchanged. Save and run the next command. The MCP process reads data on each new investigation.

```bash
python 17_capstone.py outage
```

Expect two HTTP 503 responses, one for investigation and one for restart. Both should show ticket OK, health ERROR, no history, no CPU or HTTP measurements and no pending approval. This is a missing health record in a functioning local MCP server.

2. **Restore the key to payment-api immediately**, even if the check fails. Save and rerun the investigate command to confirm recovery.
3. Create a change request. Read the evidence and copy the pending 32-character ID printed at the end.

```bash
python 17_capstone.py request
```

The operator cannot approve (403). Review the incident and target before deciding. Replace PENDING_ID in the command below with the ID returned above, without brackets.

```bash
python 17_capstone.py reject --id PENDING_ID
```

4. Run the request command again. Review the new record. For this training simulation, use the NEW ID to demonstrate the approved path.

```bash
python 17_capstone.py approve --id NEW_PENDING_ID
```

Both decisions test a wrong target and a duplicate decision (409). A successful approval has a second investigation trace and SIMULATED_RESTART. No restart occurs. If you see STALE_OR_UNAVAILABLE, stop, examine the evidence and create a new request after restoring data. A passed decision check means the policy behaved correctly, not that a service recovered.

5. Verify existing tests after restoring data. Use the second terminal.

```bash
python -m unittest -v test_latency
python 11_evaluate.py
python 16_check_api.py
```

Expect seven unit tests, eight baseline cases and twenty HTTP checks. Record your actual results. Do not add the three totals into a single quality score.

## D. Present and conclude (8 minutes)

Use HANDOFF.md to prepare a 90-second walkthrough. Show an actual request ID, tool order, the partial report and the approval outcome. Explain which evidence is missing for root-cause confirmation. Recommend release or hold and name one remaining production control with a proposed verification method.

The results/capstone.md file appends successful check summaries. A failed check stops the command, so record unexpected failures separately. The report excludes keys and raw request bodies. Review any shared material first. Keep lab.env, .env, local databases and full traces private. Stop Uvicorn with Ctrl+C.

### Troubleshooting

- Connection refused or missing trace: run client and server from this folder and wait for startup. If you use another port, set it on Uvicorn, the capstone commands and 16_check_api.py using --port.
- 401: the running API may be using a different lab.env or overriding environment variables.
- 200 instead of 503: check you changed only the service key under health in this folder.
- 503 after the exercise: restore data.json from the ZIP. Leave the reference data unchanged.
- Unknown or closed request: create a new one and copy the ID from the request command. An ordinary investigation ID cannot be approved.
