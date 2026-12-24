---
name: legacy-modernization
description: Modernize legacy applications (MERN, COBOL, PL/I, Java, C#, VB6, SQL stored procedures) using a gated 6-stage Human-in-the-Middle (HITL) lifecycle powered by the user's own LLM/IDE and deterministic Python validator agents. Preserves 100% of business logic unchanged while elevating UI, UX, performance, and security beyond the legacy app.
---

# Legacy Modernization Skill + Agent Combo

Use this skill whenever the user asks to **modernize**, **migrate**, **rewrite**, **re-architect**, or **upgrade** a legacy application (monolith, MERN, COBOL, stored procedures, multi-repo frontend/backend).

## Core Principle

> **Modernization is NOT just migrating existing code.**
> - **Business logic MUST remain 100% unchanged** (verified by rule provenance & parity fixtures).
> - **UI, UX, performance, and security MUST be elevated** beyond the legacy application.
> - **No Stage 6 development begins** until the client approves the plan at Stage 5 (HITL gate).

## 6-Stage HITL Lifecycle

Always execute these stages **in order**:

### Stage 1 — Parse & Extract Logic from Legacy
1. Create/update `project.config.json` from `project.config.json.example`:
   - Set `legacy.language` (`COBOL`, `MERN`, `javascript`, etc.), `database`, `source_paths`, `db_script_paths`, and `sensitive_data_paths` (always exclude `.env`, credentials, PII).
   - Set `target` stack and `output.modernized_dir` (`./modernized/<project-name>`).
2. Run deterministic extraction:
   ```bash
   python -m agents.inventory_agent
   python -m agents.rule_extraction_agent
   ```
3. Verify:
   - Overlapping `source_paths` / `db_script_paths` are deduplicated.
   - `node_modules/`, `build/`, `.git/`, lockfiles, and `.env` are excluded.
   - Every rule carries a deterministic `RULE-*` ID and exact `source_path:line`.
   - Flag real legacy bugs immediately (malformed routes, null crashes, schema typos, hardcoded secrets, deprecated APIs).

### Stage 2 — Document Architecture & Functionalities
Run:
```bash
python -m agents.documentation_agent
```
Produces:
- `outputs/docs/LEGACY_ARCHITECTURE.md` (routes, models, components, env vars, Mermaid diagram)
- `outputs/docs/LEGACY_FUNCTIONALITIES.md` (grouped rules, provenance, open business questions)

Review both documents and enrich them with domain context discovered while reading key files.

### Stage 3 — Plan Modernized Architecture
Run:
```bash
python -m agents.design_agent
```
Confirm with the user:
- Target stack (e.g., NestJS + Next.js 14 + MongoDB Atlas / PostgreSQL).
- Backward-compatibility strategy for existing data/users (see [security_checklist.md](references/security_checklist.md) — e.g., dual-verify legacy password hashes and upgrade to `bcrypt` on first sign-in).
- Folder convention: keep both apps inside `modernized/<project-name>/{backend,frontend}` (gitignored with `modernized/.gitkeep`).

### Stage 4 — Create Plan Document (Architecture, Design, Epics, Stories)
Run:
```bash
python -m agents.planning_agent
```
Produces:
- `outputs/plan/MODERNIZATION_PLAN.md` (target architecture, design principles, epics, user stories, acceptance criteria, open questions)
- `outputs/plan/MODERNIZATION_PLAN.json`
- `outputs/plan/client_approval.json` (`status: "pending"`)

### Stage 5 — Client Approval Gate (Human-in-the-Middle) — **STOP HERE**
- Present `MODERNIZATION_PLAN.md` and every open `Q-*` business question to the user.
- **Do NOT write modernized application code yet.**
- Wait for explicit client confirmation and record it:
  ```bash
  python -m agents.approval_agent --approve --by "<client-name>" --notes "<notes>"
  ```
- Single command for Stages 1–5 (pauses automatically at Stage 5):
  ```bash
  python scripts/run_lifecycle.py --config project.config.json
  ```

### Stage 6 — Develop, Upgrade & Verify Modernized Application
Once approved:
1. Develop module-by-module following the epics in `MODERNIZATION_PLAN.md` inside `modernized/<project-name>/{backend,frontend}`.
2. Apply **all three** reference checklists:
   - [lifecycle.md](references/lifecycle.md) — stage-by-stage completion criteria
   - [security_checklist.md](references/security_checklist.md) — remove hardcoded secrets, fix mass assignment, strict CORS, safe error handling, backward-compatible hash upgrades
   - [ux_performance.md](references/ux_performance.md) — modern responsive UI, KPIs, search/filter, inline delete confirms, SSR safety, memoized state, zero full-page reloads
3. Mark migrated rules with `modern_equivalent` and `coverage_status: "migrated"`, add parity fixtures referencing migrated `RULE-*` IDs, and verify:
   ```bash
   python scripts/coverage_gate.py --rules ./outputs/rules/rules.json --fail-on-gap
   python scripts/parity_runner.py --old ./legacy-source --new ./modernized/<project-name> --fixtures ./outputs/fixtures --report ./outputs/reports/parity.json
   ```
4. Never commit real `.env` secrets or `modernized/<project-name>/` inside the agent repo (keep `modernized/.gitkeep`).
5. Before declaring production ready, verify live HTTP responses, CORS origins between frontend/backend, and both empty/error/success UI states (including admin views for role-gated users).

## Quick Reference Files
- [references/lifecycle.md](references/lifecycle.md)
- [references/security_checklist.md](references/security_checklist.md)
- [references/ux_performance.md](references/ux_performance.md)
- [templates/MODERNIZATION_PLAN.md](templates/MODERNIZATION_PLAN.md)
- [templates/client_approval.json](templates/client_approval.json)
