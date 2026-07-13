# Methodology

The governance model behind the pipeline. It defines *who does what*, *what can't be skipped*, and *how every change stays auditable* — independent of language, framework, or which AI models you plug in.

The whole framework rests on four principles:

1. **One task at a time.** No new task starts until the current one is merged and the main branch is green.
2. **The human owns every merge.** Agents propose; a person decides what reaches `main`.
3. **A single file is the source of truth.** Pipeline state — task graph, status, dependencies — lives in one place (`STATE.json`). If any other document disagrees with it, it loses.
4. **Nothing ships silently.** Every task leaves a written, structured trail: what changed, what was assumed, what risks remain.

---

## Agent roles

Each agent has a single responsibility and a bounded set of paths it is allowed to touch. Separation of concerns is enforced, not suggested: an agent that plans does not write application code, and an agent that writes code cannot rewrite the plan.

| Agent | Responsibility | Allowed to write | Risk tier |
|-------|----------------|------------------|-----------|
| **Planner** | Break work into tasks with explicit dependencies and risk tiers; maintain governance files. Never writes app code. | coordination files, spec | LOW–MED |
| **Executor** | Implement one assigned task at a time, only within the paths that task permits. | source, config, templates, tests | MED–HIGH |
| **Reviewer** | Code review, Definition-of-Done check, update the source-of-truth state after merge. | coordination files (read everything) | LOW |
| **Complexity Manager** | Detect blockers, re-order work, trigger re-planning when a wave stalls. | coordination files (read everything) | MED |
| **Integration Guard** | Catch cross-task conflicts before they reach the main branch. | coordination files (read everything) | MED |

The framework is model-agnostic: any assistant that can read and write files can fill a role (Claude Code, Codex, Qwen Coder, Goose, others).

---

## Risk-based routing

Not every task deserves the same model or the same scrutiny. Work is classified by risk tier, and the tier determines who does it:

```
HIGH   security · auth · PII · policy · audit · cost-sensitive   →   strongest model or human review
MED    features · wiring · integrations · database writes        →   coding-specialised model
LOW    docs · test boilerplate · refactors · templates           →   fast / cheap model
```

This is the rule that de-risks AI-assisted delivery for a client: **the sensitive code path is never left to an unsupervised low-cost model.** The more a task can leak data, weaken security, or run up cost, the closer a human stays to it.

---

## Task lifecycle

Every task runs in isolation so a failure never contaminates the main branch:

```
1 task = 1 branch = 1 isolated worktree

  1. Create an isolated worktree/branch for the task
  2. Implement the task there — only within its allowed paths
  3. Run the full test suite → PASS is mandatory before merge
  4. Open a PR → review → merge
  5. Remove the worktree
  6. Update the source-of-truth state: status → DONE, post-merge smoke test → PASS
```

**The main branch must always be green.** A new task does not start until the previous one is merged and the smoke test passes. If the post-merge smoke test fails, the task is flagged `NEEDS_REVIEW` and the pipeline halts rather than piling a new task on a broken base.

---

## Definition of Done

A task is not "done" because a model said so. It is done only when **all** of the following hold:

- **Lint / static analysis PASS**
- **Test suite PASS** (exit code 0, run against a real dependency where relevant — e.g. a real database, not a mock)
- A **HANDOFF document** exists, with a correlation ID, a diff summary, and status `DONE`
- The **source-of-truth state is updated** (status, timestamp, post-merge smoke test result)
- **No file outside the task's allowed paths was modified**

No criterion is optional. A green model output that misses any gate goes back.

---

## Stop conditions

Certain situations trigger an immediate halt — the agent does not "try to fix and continue," it stops and hands off for review:

- **A file outside the task's allowed paths was modified** → write a `NEEDS_REVIEW` handoff, stop, flag the unauthorized path.
- **A syntax / compile error is detected** → stop before committing; fix first.
- **The test suite fails after implementation** → stop; do not open the next task; set status `NEEDS_REVIEW`.

---

## Emergency stops

Three classes of event demand an immediate, unconditional HALT — regardless of task progress. Each produces a timestamped `HALT` record and escalates to a human. This is the layer that makes the framework safe to point at sensitive data.

| Trigger | Meaning | First action |
|---------|---------|--------------|
| **PII_LEAK** | Personally identifiable data appeared in a log or API response | Stop all activity; escalate to human review |
| **SECRET_LEAK** | A credential, token, or password appeared in code or logs | **Revoke the secret first**, before any other action; then stop |
| **COST_EXPLODE** | Estimated infrastructure cost exceeded the defined budget | Stop scheduled jobs / polling; escalate |

The HALT record documents the trigger, the detecting agent, and the action taken — **without ever including the sensitive value itself.**

---

## Auditability: the HANDOFF

Every task closes with a HANDOFF — a structured record, not a chat log. It is the artifact that lets you tell a client *exactly* what happened and why it was safe to ship. Shared schema (agents may not alter it):

```markdown
# HANDOFF — <TASK_ID>

From: <agent>   To: <next agent>   Date: <ISO8601>
Model: <model used>   correlation_id: <UUID v4>

## Status
[DONE | NEEDS_REVIEW | BLOCKED]

## What changed
- <file>: <short description of the change>

## Diff summary
Files changed: N   +X / -Y lines   Branch: task/<task_id>

## Test run
Command: <test command>   Result: [PASS | FAIL]

## Assumptions made
- [A1] <assumption> — <how it was verified>

## Open risks / residual TODOs
- <description> → Mitigation: <action>

## Next step
<next task> — <suggested agent>
```

The **assumptions** and **open risks** sections are the point. They force every agent to surface what it took for granted and what remains imperfect — turning "the AI wrote it" into a defensible, reviewable decision.

---

## Logging & error standards

Consistency here is what makes the audit trail actually usable:

- **Structured JSON logs only.** Every entry carries a timestamp, level, `correlation_id`, `run_id`, `task_id`, message, and context.
- **Never log secrets.** No credentials, tokens, or passwords in any log entry, ever.
- **Never fail silently.** Every exception is logged. 5xx errors log at ERROR with a stack trace; 4xx at WARNING (no stack trace in production); unhandled exceptions log at CRITICAL and raise an alert.
- **A typed error hierarchy** (validation / infrastructure / external-integration) so failures map to predictable HTTP status codes and log levels.

---

## Planning: waves, dependencies, parallelism

Work is grouped into **waves** tied to milestones. A wave has an explicit entry condition (usually "previous wave DONE") and an exit condition ("all tasks DONE + tests PASS + no high-risk item left open").

Within a wave, the Planner maps dependencies as a graph — each task declares what it is `blocked_by` and what it `blocks` — and marks which tasks touch **disjoint paths** and can therefore run in parallel. Tasks that share paths are serialized to avoid merge conflicts before they happen.

The result is a schedule where independent work runs concurrently and dependent work waits — deliberately, not by accident.

---

*Reference implementation: [sdi-ops-monitor](https://github.com/MaurizioLisanti/sdi-ops-monitor) — a production-grade e-invoicing observability service built end-to-end with this methodology.*
