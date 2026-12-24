# Day 3, Module 11 | API deployment and operations

Use this folder for Labs 25–27. The application uses synthetic data, scripted model decisions, real LangGraph and a local read-only MCP server. All restarts are simulated. Keep this single-process classroom service on loopback. The two shared lab keys illustrate role separation. They do not identify individual users.

## Lab 25 | Run the service locally (30 min)

Use Python 3.12 and the Module 10 environment or create one with `python -m venv .venv`. Activate it in each terminal. PowerShell uses `.venv\Scripts\Activate.ps1`, Git Bash uses `source .venv/Scripts/activate` and Linux uses `source .venv/bin/activate`. Work in the directory containing api.py.

In terminal 1 run these steps. Wait for the server startup message.

```bash
python -m pip install -r requirements.txt
python -m pip check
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

## Troubleshooting

- Connection refused: wait for startup, confirm the port and keep terminal 1 open. For port 8001 change both the server port and the checker's --port option.
- 401 or 403: use the correct value from the environment used by that running service. Local and VM keys differ.
- 409: check the target and whether the request is still pending. 422: check field names and replace any placeholder IDs.
- 503: check the trace, MCP server file and active interpreter. If Windows subprocess creation fails use Python 3.12, one process and the supplied Uvicorn command without --reload.
- Older CLI exercises retain their own arguments and policy.sqlite. The API uses results/requests.sqlite and matches ticket_id to the internal ticket parameter.
