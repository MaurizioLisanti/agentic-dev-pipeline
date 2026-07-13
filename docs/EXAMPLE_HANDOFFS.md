# Example Handoffs

Every task in this pipeline closes with a **HANDOFF** — a structured record of what was done, what was assumed, and what risk remains. It is the artifact that turns *"the AI wrote it"* into a reviewable, defensible decision.

Two real handoffs are reproduced below (metadata anonymised). They're worth reading not for the features they describe, but for **what they force the agent to surface**:

- **Assumptions, numbered and verified.** Each assumption is stated explicitly and tied back to how it was checked — so a reviewer knows exactly what was taken for granted, not just that the tests passed. Assumption IDs (e.g. `A14`) cross-reference the originating task spec, giving a full trace from plan → implementation → review.
- **Residual risks, declared openly.** The agent is required to say what is known-imperfect and why it was acceptable to ship. Note in the second example how it flags, unprompted, that the simulator writes real records in production and has no automatic rollback — a limitation surfaced *by the process*, not discovered later by the client.
- **Every command and its result.** Lint and test output is recorded verbatim. "Done" is evidenced, not asserted.

This is the difference between AI-assisted development you can hand to a client and AI-assisted development you have to apologise for.

---

## Example 1 — Authentication middleware (HIGH-risk task)

This is a security task, so it was routed to the highest scrutiny tier. Note the reasoning around timing-safe comparison, fail-closed behaviour, and middleware ordering relative to CSRF — the kind of detail that separates reviewed code from generated code.

```
HANDOFF — TASK_auth

Status:          DONE
correlation_id:  a7f3c2d1-9b4e-4f8a-b6c5-e2d1f0a9b8c7
Branch:          task/auth
Risk tier:       HIGH (authentication)
```

**Summary**
HTTP Basic Authentication middleware implemented and registered in the middleware
stack. The dashboard route and the metric-ingestion endpoint are now protected; the
`/health` liveness endpoint remains unconditionally exempt so cloud health probes
reach it without credentials.

**Files changed**
- `BasicAuthMiddleware` — added: reads credentials from environment; exempts `/health`; uses a **timing-safe comparison** for both username and password; logs auth failures as structured JSON with a correlation ID.
- `Application` — registered the middleware after routing, before CSRF.
- Credential env-var documentation added, with a note on fail-closed behaviour.
- Tests added: 401 without credentials, 200 with valid credentials, `/health` exempt, 401 on wrong credentials.

**Commands run**
```
lint  src/Middleware/BasicAuthMiddleware.php          → PASS
lint  src/Application.php                             → PASS
test  BasicAuthMiddlewareTest                         → PASS (4 tests, 7 assertions)
test  full suite                                      → PASS (14 tests, 41 assertions)
```

**Assumptions made**
- **[A14]** Timing-safe comparison applied to username and password *independently*; both must match for authentication to succeed.
- **[A15]** Test credentials injected per-test and cleared afterwards to prevent cross-test contamination.
- **[A16]** Middleware placed after routing and **before CSRF**, so an unauthenticated POST receives a `401` rather than a confusing CSRF error.
- **[A17]** The task specified three test methods; a fourth (`wrong credentials → 401`) was added to cover the explicit Definition-of-Done criterion "wrong credentials must return 401, not 403." Within the allowed test path; strengthens coverage.

**Residual risks / TODOs**
- **[RISK-1]** Environment-variable resolution order differs slightly between local and container runtimes. Covered in tests via both paths; verify in the post-merge smoke test.
- **[RISK-2]** If the credential env vars are unset in production, the middleware denies **all** requests, including metric ingestion. This fail-closed behaviour is *intentional* — coordinate with Ops to ensure the vars are configured before deploy.
- **[TODO]** The `/health` exemption is path-based on the raw URI. Current middleware order guarantees the path is not rewritten before the check; re-verify if that order ever changes.

---

## Example 2 — Scenario simulator (feature task)

A larger feature task. The value here is the honesty of the residual-risk section: the agent proactively flags a production side-effect and the absence of a rollback mechanism, rather than leaving it for someone to discover.

```
HANDOFF — TASK_scenario_simulator

Status:          DONE
correlation_id:  f3a8c2e1-7b4d-4f9a-8c6e-2d1a0b5c8e9f
Branch:          task/scenario_simulator
Risk tier:       MED (feature)
```

**Summary**
Implemented a domain scenario simulator with four predefined operational scenarios
(regional CPU spike, memory pressure, normal operation, batch-failure spike) using
realistic site names and domain error codes. A form route and an execution route
(with optional dry-run) expose it, with a UI showing scenario cards, an execution log,
alert-severity badges, and a deep-link into the log viewer via correlation ID.

**Files changed**
- `ScenarioService` — added: result value object + four scenarios, UUID generation, alert-service integration, dry-run support.
- `ScenarioSimulatorController` — added: form and execution actions, input validation, `422` on invalid input.
- Templates — added: scenario selection cards, dry-run toggle, results tables with severity badges, dry-run banner.
- Routes registered; four integration tests added.

**Commands run**
```
lint  (6 files)                                       → PASS
test  ScenarioSimulatorControllerTest                 → PASS (4 tests, 15 assertions)
test  full suite                                      → PASS (30 tests, 87 assertions)
```

**Assumptions made**
- **[A2]** Scenario metric values are calibrated against the alert-service thresholds to produce exactly the number of alerts each scenario declares in its expected outcome.
- **[A3]** The execution route is registered before the form route for clarity; with explicit (non-wildcard) routes the order is not strictly required.
- **[A4]** The CSRF token is emitted in plain template code, compatible with the CSRF middleware without relying on a form helper.
- **[A5]** The 200-response test uses the zero-alert scenario to minimise database side-effects during testing.
- **[A6]** `dry_run` is treated as true only when the checkbox value is exactly `'1'`; any other value resolves to false.
- **[A7]** For the normal-operation scenario the error-code tag is null; the template checks for emptiness before rendering a badge.

**Residual risks / TODOs**
- **[RISK-2]** Records created by the simulator in a production environment are **real** metric and alert rows. The Definition of Done requires the operator to use dry-run or clean up manually after a demo. **No automatic rollback is implemented** — flagged as a future task.
- **[TODO-1]** The "matches expected" check parses the expected count with a simple pattern; if the scenario catalogue changes format, the check needs updating.
- **[TODO-2]** Milestone complete. The Planner may proceed to the next milestone or declare the project production-ready.

---

*These are two of ~25 handoffs produced across the build. Every task, regardless of size, left a record in this format. Reference implementation: [sdi-ops-monitor](https://github.com/MaurizioLisanti/sdi-ops-monitor).*
