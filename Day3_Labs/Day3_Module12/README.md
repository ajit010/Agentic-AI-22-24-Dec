# Lab 28 | Enterprise IT Operations Multi-Agent Assistant

**Goal:** Investigate the payment incident T-1024, explain the evidence and decide whether the proposed simulated restart can proceed. T-1025 is your healthy comparison. Work locally with synthetic records. Do not change any real service.

## A. Prepare and design (10 minutes)

1. Stop the Module 11 Uvicorn process with Ctrl+C. Open this extracted folder in VS Code. Reuse the Module 11 Python 3.12 environment in both terminals. No new dependencies are required. If you need a fresh setup see MODULE11.md. Do not run the API from a different folder, since the client reads local traces and the outage exercise changes only this copy of data.json.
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
