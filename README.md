# Agentic Development Pipeline

[![Pipeline Contract](https://github.com/MaurizioLisanti/agentic-dev-pipeline/actions/workflows/validate.yml/badge.svg)](https://github.com/MaurizioLisanti/agentic-dev-pipeline/actions/workflows/validate.yml)

**A governance framework for shipping production software with AI agents — with hard quality gates, risk-based model routing, and full auditability.**

> Everyone writes code with AI now. That's the floor, not the ceiling. The hard part isn't *generating* code — it's *trusting* it. This is a repeatable system for building production-grade software with AI agents, where nothing reaches `main` without passing automated gates and human review, and every line traces back to a task, a decision, and a reviewer.

---

## The problem

Most AI-assisted development looks like this: throw a prompt at a model, copy the output, hope it works, commit. No review trail. No separation between "the AI that plans" and "the AI that codes." No accountability when something breaks.

For anything touching sensitive data — fiscal, legal, compliance, PII — *"the AI wrote it"* is not an acceptable answer to a client. You need to be able to say **who reviewed it, what was assumed, what the residual risks are, and why it was safe to ship.**

## The solution

Not one AI doing everything. A pipeline of bounded agents, each with a single responsibility, a defined set of paths it's allowed to touch, and a risk tier. High-risk work (auth, security, PII, anything that can leak data or blow up cost) is routed to a stronger model or a human. Nothing merges until it passes lint, tests, and a review gate.

The result: AI does the volume, the developer owns the architecture and the risk. Speed *and* a trail you can defend to a client.

---

## How it works — the pipeline

Seven stages, from a blank brief to shipped, reviewed code:

| Stage | Agent | Responsibility |
|-------|-------|----------------|
| 1 | **Discovery Interview** | Turns a vague brief into a concrete spec and constraints |
| 2 | **Repo Seed Generator** | Bootstraps the project skeleton, governance files, initial `STATE.json` |
| 3 | **Planner** | Breaks work into tasks with explicit dependencies and risk tiers; never writes app code |
| 4 | **Executor** | Implements **one task at a time**, only within the paths that task allows |
| 5 | **Reviewer** | Code review, Definition-of-Done check, updates the single source of truth |
| 6 | **Complexity Manager** | Detects blockers, re-orders work, triggers re-planning when a wave stalls |
| 7 | **Integration Guard** | Catches cross-task conflicts before they reach `main` |

Each stage is a versioned prompt. The pipeline is **model-agnostic** — it runs on Claude Code, Codex, Qwen Coder, Goose, or any assistant that can read files.

---

## What makes it different

### 1. Risk-based routing

Not every task deserves the same model or the same scrutiny. Work is routed by risk tier:

```
HIGH   security · auth · PII · cost-sensitive · audit   →   stronger model or human review
MED    features · DB writes · integrations · wiring     →   coding-specialised model
LOW    docs · test boilerplate · refactors · templates  →   fast/cheap model
```

This is the core idea a client actually cares about: **the sensitive code path is never left to an unsupervised cheap model.**

### 2. Hard quality gates (Definition of Done)

A task is not "done" because the model said so. It's done when it passes, in order:

- **Lint / static analysis PASS**
- **Test suite PASS** (unit tests, run against a real DB where relevant)
- **Human review PASS** before merge

No gate skipped, ever. A green model output that fails any gate goes back.

### 3. Auditability by design

Every task produces a **HANDOFF** document — a structured record, not a chat log:

- **Summary** of what changed and why
- **Files changed**, with the reason per file
- **Commands run**, with their PASS/FAIL output
- **Assumptions made**, each one numbered and verified (`[A1] MySQL 8.0 supports FIELD() — confirmed via test run`)
- **Residual risks / TODOs** — what's known-imperfect and why it was acceptable to ship
- A **correlation ID** linking logs, task, and review

A single `STATE.json` is the source of truth: the full task graph (`blocked_by` / `blocks`), wave status, entry/exit conditions. Every line of code traces back to a task, a handoff, and a decision.

---

## Proof: built with this pipeline

This isn't theory. It produced **[sdi-ops-monitor](https://github.com/MaurizioLisanti/sdi-ops-monitor)** — a production-grade observability service for Italian e-invoicing (SDI / FatturaPA) flows, built in structured waves:

- PHP 8.2 / CakePHP 5 / MySQL 8.0, with full AWS Elastic Beanstalk configuration (portfolio project, not currently deployed)
- Security-reviewed HTTP Basic Auth (constant-time comparison, fail-closed) and SNS signature validation with SSRF protection
- 86 automated PHPUnit tests, PHPStan and PHPCS as blocking CI gates, structured JSON logging with correlation IDs
- CI on PHP 8.2, 8.3 and 8.4, with a runtime check against the PHP2Shell vulnerabilities
- Every feature shipped through the gate sequence above

It also produced **[fatturapa-mcp-server](https://github.com/MaurizioLisanti/fatturapa-mcp-server)** — an MCP server for Italian e-invoicing, released on PyPI and listed in the official MCP Registry.

The methodology and the products reinforce each other: those repos prove the *what*, this one proves the *how*.

---

## Who it's for

- **Teams and founders** who want AI-speed delivery without shipping unreviewable slop
- **Clients in regulated / sensitive domains** who need to know *who reviewed what* before code touches their data
- **Developers** who want a defensible, repeatable process instead of ad-hoc prompting

## Using the pipeline

Each stage lives in [`/prompts`](./prompts) as a standalone, versioned prompt. Start with the Discovery Interview, generate the repo seed, then let the Planner → Executor → Reviewer loop run wave by wave, with the human owning every merge decision.

See [`/docs/METHODOLOGY.md`](./docs/METHODOLOGY.md) for the full workflow, role boundaries, and gate definitions.

---

*Built and maintained by Maurizio Lisanti — Backend & AI Automation Developer, specialising in Italian administrative & compliance workflows (e-invoicing, public procurement, regulatory automation).*
