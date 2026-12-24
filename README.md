# Legacy Modernization Skill

A portable **Agent Skill (`SKILL.md`)** that guides **your own LLM and IDE** (Claude Code, Antigravity, Cursor, OpenCode, GitHub Copilot) through a disciplined **6-stage Human-in-the-Middle (HITL) legacy modernization lifecycle**.

> **Core Principle:** Keep **100% of business logic unchanged** (proven by deterministic `RULE-*` provenance & parity fixtures) while **elevating UI, UX, performance, and security** beyond the legacy application.

## 6-Stage HITL Lifecycle

1. **Parse & Extract Logic** — Inventory legacy artefacts, exclude sensitive paths (`.env`), extract deterministic `RULE-*` rules and open business questions.
2. **Document Legacy App** — Produce `LEGACY_ARCHITECTURE.md` and `LEGACY_FUNCTIONALITIES.md`.
3. **Plan Modern Architecture** — Map legacy rules to target stack layers and backward-compatible data strategies.
4. **Create Plan Document** — Emit `MODERNIZATION_PLAN.md` (architecture, design, epics, user stories) and `client_approval.json`.
5. **Client Approval Gate (HITL)** — **STOP** until the client reviews the plan and answers open questions.
6. **Develop & Verify** — Build inside `modernized/<project-name>/{backend,frontend}`, upgrade UI/UX/performance/security, and validate Coverage Gate (`COV-001`–`COV-005`) + parity fixtures.

## Repository Structure

```
legacy-modernization-skill/
├── skills/legacy-modernization/
│   ├── SKILL.md                     # Main 6-stage HITL instructions
│   ├── references/
│   │   ├── lifecycle.md             # Stage exit criteria & guardrails
│   │   ├── security_checklist.md    # Secrets, mass assignment, CORS, legacy hash upgrade
│   │   └── ux_performance.md        # UI/UX & performance elevation rubric
│   └── templates/
│       ├── MODERNIZATION_PLAN.md    # Stage 4 plan template
│       └── client_approval.json     # Stage 5 HITL sign-off record
└── README.md
```

## Installation

Copy `skills/legacy-modernization/` into your IDE's skills directory:
- **Claude Code**: `.claude/skills/legacy-modernization/`
- **Antigravity**: `~/.gemini/antigravity/skills/legacy-modernization/`
- **Cursor / OpenCode / Copilot**: Reference `skills/legacy-modernization/SKILL.md` in project rules or instructions

Then prompt your AI assistant:

> *"Modernize this legacy application using the `legacy-modernization` skill."*

## Companion Agent Repo

For the optional deterministic Python validator agents (`inventory_agent`, `rule_extraction_agent`, `documentation_agent`, `planning_agent`, `approval_agent`, `coverage_gate`, `parity_runner`), see `legacy-modernization-agent`.
