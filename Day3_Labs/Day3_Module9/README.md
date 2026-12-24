# Day 3, Module 9 | Guardrails and approval

Allow 28 minutes per lab. Use this extracted folder with Python 3.12 and your Module 8 virtual environment. If starting fresh, run `python -m venv .venv` and activate with `.venv\Scripts\Activate.ps1` in PowerShell, `source .venv/Scripts/activate` in Git Bash or `source .venv/bin/activate` on Linux. Run `python -m pip install -r requirements.txt` and `python -m pip check`.

Use synthetic data only. The workflow uses real local LangGraph and MCP calls with scripted decisions. No cloud account, API key, Docker or separate server terminal is needed.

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
