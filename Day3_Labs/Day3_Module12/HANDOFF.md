# Incident handoff | Lab 28

## Ninety-second briefing

1. What did the customer report? What can the tools actually confirm?
2. Draw the API, supervisor, specialist tools, state, evidence store and approval decision. Identify what used a live model and what used scripted decisions.
3. Show one trace and explain why the healthy route stops early.
4. Explain what changed during the outage and why the restart could not proceed.
5. Show a decision record and make a release recommendation.

## Evidence to capture

| Check | Your observation or trace ID |
|---|---|
| T-1024 application, status, CPU and prior incident | |
| T-1025 skipped step and healthy restart outcome | |
| Missing input and restricted goal | |
| Health failure, retained facts and omitted fields | |
| Rejected request ID | |
| Approved request ID and fresh review trace | |
| Wrong role, wrong target and repeated approval | |
| Unit, workflow and HTTP test results | |
| Model mode and limits of this demonstration | |

## Readiness review

For each control, mark demonstrated, partial or missing. Name the next verification step for a missing control.

- Independent identities and approval authority
- Secret storage and rotation
- Shared durable state and backups
- Readiness checks and dependency monitoring
- Evaluation against live models, representative inputs and latency targets
- Controlled deployment, rollback and recovery verification

End with one sentence on what you recommend doing next and who should own it.
