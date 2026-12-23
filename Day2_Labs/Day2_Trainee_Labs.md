# Day 2 | IT operations agents and workflows

Investigate a payment failure using ticket T-1024. Compare T-1025, a resolved order incident. All records come from the supplied data.json. The labs run locally and simulate any change to a service.

## Before Lab 10

1. Extract **Day2_Labs.zip**. Open the folder containing requirements.txt in VS Code. Use the combined folder for all nine labs. Keep the earlier module ZIPs separate.
2. Use Python 3.12. Open a terminal in that folder and run the following commands.

```bash
python --version
python -m venv .venv
```

3. Activate the environment using the command for your terminal.

| Terminal | Command |
|---|---|
| Windows PowerShell | `.venv\Scripts\Activate.ps1` |
| Windows Command Prompt | `.venv\Scripts\activate.bat` |
| Windows Git Bash | `source .venv/Scripts/activate` |
| Linux or macOS | `source .venv/bin/activate` |

4. Install once with internet access. Check for dependency conflicts.

```bash
python -m pip install -r requirements.txt
python -m pip check
```

**Core path.** All commands below run without an API key, GCP account or Docker. Offline model decisions follow scripts or templates. ADK, LangChain, LangGraph, SQLite and local MCP calls run in Python. Use a fresh folder for the first run.

**Optional Gemini path.** Copy .env.example to .env using your editor. Set GOOGLE_API_KEY privately and use a compatible model available to your account in GEMINI_MODEL. Append `--live` to one normal command in Lab 10, 11, 16 or 17. Compare the model response with the tool result. Live responses and quota vary. Omit the flag to return to the offline path. Keep fault tests offline.

## Module 4 | Google ADK and Tachyon

### Lab 10 | Inspect an agent run

Open 01_adk_agent.py. Find RULES, the Agent constructor, tools and before_tool_callback. Predict what the guard will block. Then run each command separately.

```bash
python 01_adk_agent.py --ticket T-1024
python 01_adk_agent.py --ticket T-1025
python 01_adk_agent.py --ticket T-9999
```

**Check.** Follow REQUEST, RESULT, FINAL and SESSION. Expect OPEN and P1 for payment-api, RESOLVED and P3 for orders-api, then TICKET_NOT_FOUND. Each process starts a fresh session.

**Try an edit.** Change the ticket priority for T-1024 in data.json from P1 to P2. Save, rerun the first command and check RESULT. Restore P1 and rerun before continuing. The offline model follows scripted turns, so changing instructions alone will not change its logic.

**Tachyon design exercise.** Use diagram 05 in Day2_Architecture.pdf. Mark who would authenticate the client, where ticket access would be checked and what the audit log would record. Leave unconfirmed platform capabilities open until you have approved documentation. No Tachyon login is required.

## Module 5 | LangChain and LangGraph

### Lab 11 | Write for two audiences

```bash
python 02_langchain.py
python 02_langchain.py --audience manager
python 02_langchain.py --ticket T-9999
```

**Check.** Compare TOOL, PROMPT and ANSWER. The manager receives a shorter update for the same record. The unknown ticket stops before formatting. Find lookup.invoke and chain.invoke in 02_langchain.py.

### Lab 12 | Trace the graph

```bash
python 03_langgraph_workflow.py --diagram
python 03_langgraph_workflow.py --ticket T-1025
python 03_langgraph_workflow.py --ticket T-9999
```

**Check.** Open investigation.mmd as text to see possible routes. Compare the printed nodes with after_ticket and after_health in investigation.py. Only T-1024 runs history_check. T-1025 returns HTTP 200. The missing ticket skips health.

### Lab 13 | Retrieve saved context

```bash
python 04_memory.py --thread A --ticket T-1024
python 04_memory.py --thread B --ticket T-1025
python 04_memory.py --thread A --ask application
python 04_memory.py --thread A --ask cpu
python 04_memory.py --thread B --ask cpu
python 04_memory.py --thread C --ask cpu
```

**Check.** Expect payment-api, 96%, 35% and NO_CONTEXT for the four questions. Every command starts a new process. SQLite retains each thread in memory.sqlite. A follow-up reads a snapshot, so it cannot establish current health.

### Lab 14 | Pause, decide and verify

Start one request, inspect the pending target and reject it. Use a fresh thread name for each new request. Reuse that same name for its review and decision.

```bash
python 05_human_approval.py --thread R --ticket T-1024
python 05_human_approval.py --thread R --status
python 05_human_approval.py --thread R --decision reject
```

Try approval and then a failed recovery on separate threads.

```bash
python 05_human_approval.py --thread A --ticket T-1024
python 05_human_approval.py --thread A --decision approve
python 05_human_approval.py --thread F --ticket T-1024 --simulation fail
python 05_human_approval.py --thread F --decision approve
python 05_human_approval.py --thread B --ticket T-1025
```

**Check.** Expect REJECTED, VERIFIED_IN_SIMULATION, ESCALATE and NO_ACTION. Lab 14 stores approvals in approvals.sqlite, separate from Lab 13. No real restart occurs.

**Optional challenge.** Start a fresh request on thread D for T-1024. Before approving it, change payment-api CPU from 96 to 10 in data.json. Save and approve D. Expect STALE_EVIDENCE. Restore 96 before continuing.

## Module 6 | Model Context Protocol

### Lab 15 | Discover and call the server

Open 06_mcp_server.py and find the tool, resource and prompt decorators. The client launches the server over standard input and output. Use one terminal.

```bash
python 07_mcp_client.py list
python 07_mcp_client.py ticket
python 07_mcp_client.py health
python 07_mcp_client.py history
python 07_mcp_client.py resource
python 07_mcp_client.py prompt
python 07_mcp_client.py ticket --ticket ABC
python 07_mcp_client.py ticket --ticket T-9999
```

**Check.** Find three tools, the HTTP 503 runbook and the incident_brief prompt. Distinguish malformed input (MCP_TOOL_ERROR) from a valid ID with no matching record (TICKET_NOT_FOUND).

**Configure the server.** Add “Read only.” to the existing get_ticket_status docstring inside its quotation marks. Save and run the list command again. Check the new description, then undo the edit.

### Lab 16 | Check the agent’s tool requests

```bash
python 08_mcp_agent.py --case status
python 08_mcp_agent.py --case health
python 08_mcp_agent.py --case history
python 08_mcp_agent.py --fault target
python 08_mcp_agent.py --fault restart
```

**Check.** Count one, two and three successful lookups. Find T-0988 in the history result. The last two runs block a target mismatch and an unapproved tool before the proposed second call executes.

## Module 7 | Multi-agent workflows

### Lab 17 | Follow the supervisor

```bash
python 09_multi_agent.py --goal status
python 09_multi_agent.py --goal health
python 09_multi_agent.py --goal investigate
python 09_multi_agent.py --ticket T-1025
```

**Check.** Compare PLAN with DELEGATE. Expect 1, 2, 3 and 2 attempts. In team.py, find where route skips history for a healthy application. In make_worker, trace the application name back to ticket evidence. Each run starts with empty evidence.

### Lab 18 | Test stopping conditions

Predict which cases will reach the health tool. Run each command and compare the final reason and attempt count with the table.

```bash
python 10_controlled_workflow.py --case normal
python 10_controlled_workflow.py --case healthy
python 10_controlled_workflow.py --case missing
python 10_controlled_workflow.py --case unknown
python 10_controlled_workflow.py --case outage
python 10_controlled_workflow.py --case invalid
python 10_controlled_workflow.py --case repeat
python 10_controlled_workflow.py --case budget
python 10_controlled_workflow.py --case wrong-target
python 10_controlled_workflow.py --case restart
```

| Case | Expected outcome | Worker attempts |
|---|---|---:|
| normal | COMPLETE | 3 |
| healthy | HEALTHY_SKIP_HISTORY | 2 |
| missing | CLARIFY | 0 |
| unknown | TICKET_NOT_FOUND | 1 |
| outage | HEALTH_UNAVAILABLE | 2 |
| invalid | INVALID_SPECIALIST | 0 |
| repeat | REPEATED_DELEGATION | 0 |
| budget | BUDGET_REACHED | 1 |
| wrong-target | SCOPE_BLOCKED | 2 |
| restart | APPROVAL_REQUIRED | 0 |

**Check.** Only normal and healthy reach the health tool. The outage case simulates failure before lookup. Keep the ticket details and omit unverified metrics. Restart stops with a referral to Lab 14.

**Try an edit.** In 10_controlled_workflow.py change the budget case from 1 to 2. Rerun that case. Health now completes and the supervisor stops before history. Restore 1.

## Finish

Write a two-sentence incident update. Include one current observation, explain what T-0988 contributes and leave the cause open. Identify which step requires human approval.

- If imports fail, reactivate the environment and repeat the installation in the folder containing requirements.txt.
- If a thread already exists, use a new identifier consistently for that exercise.
- If MCP fails to start, confirm that 06_mcp_server.py, connection.py and data.json are together. Keep server diagnostic output off standard output.
- If a live call fails, remove --live and continue. Keep .env, local databases and .venv private.

Restore the original data and code. Run `deactivate` and keep the folder for Day 3.
