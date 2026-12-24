# Legacy Modernization — Skill + Agent Combo

A portable **Agent Skill (`SKILL.md`) + Python Validator Agents** combo that turns **your own LLM and IDE** (Claude Code, Antigravity, Cursor, OpenCode, GitHub Copilot) into a disciplined, auditable legacy modernization engine.

> **Core Principle:** Keep **100% of business logic unchanged** (proven by deterministic `RULE-*` provenance & parity fixtures) while **elevating UI, UX, performance, and security** beyond the legacy application.

## 6-Stage HITL Lifecycle

```
1. Parse & Extract Logic  ──▶  InventoryAgent + RuleExtractionAgent
2. Document Legacy App    ──▶  DocumentationAgent (LEGACY_ARCHITECTURE.md, LEGACY_FUNCTIONALITIES.md)
3. Plan Modern Arch       ──▶  DesignAgent (target-stack mappings)
4. Create Plan Document   ──▶  PlanningAgent (MODERNIZATION_PLAN.md: architecture, design, epics, stories)
5. Client HITL Gate       ──▶  ApprovalAgent (HARD STOP until client approves)
6. Develop & Verify       ──▶  BuildAgent + CoverageAgent + ParityAgent → modernized/<app>/{backend,frontend}
```

## What's Inside

```
legacy-modernization-skill/
├── skills/legacy-modernization/     # Portable Agent Skill (copy into Claude Code / Antigravity / Cursor)
│   ├── SKILL.md                     # 6-stage HITL workflow instructions
│   ├── references/                  # Lifecycle, security, and UI/UX/performance checklists
│   └── templates/                   # Plan & approval templates
├── agents/                          # Python stdlib agents (inventory, extraction, docs, design, plan, approval, build, coverage, parity)
├── core/                            # Pluggable parsers (COBOL, JS/MERN), DB extractor, rule store, coverage gate
├── scripts/
│   ├── run_lifecycle.py             # End-to-end 6-stage HITL runner
│   ├── coverage_gate.py             # Standalone COV-001–COV-005 gate CLI
│   └── parity_runner.py             # Fixture-based parity runner CLI
├── tests/                           # Regression tests (10/10 passing, stdlib compatible)
├── modernized/.gitkeep              # Keeps empty folder tracked; ignores generated projects inside
└── project.config.json.example      # Sample configuration
```

## Quick Start

### Option A — Use as an Agent Skill (Recommended)
Copy `skills/legacy-modernization/` into your IDE's skills directory (e.g., `~/.gemini/antigravity/skills/` or `.claude/skills/`), then ask your AI assistant:

> *"Modernize this legacy application using the `legacy-modernization` skill."*

### Option B — Run the Python Agents Directly
```bash
# 1. Configure
cp project.config.json.example project.config.json
# Edit legacy.language, source_paths, target stack, sensitive_data_paths, output.modernized_dir

# 2. Run Stages 1–5 (automatically pauses at Client HITL Approval Gate)
python scripts/run_lifecycle.py --config project.config.json

# 3. Review outputs/plan/MODERNIZATION_PLAN.md, then approve & run Stage 6
python scripts/run_lifecycle.py --config project.config.json --approve --by "<your-name>"

# 4. Run Coverage Gate & Parity standalone
python scripts/coverage_gate.py --rules ./outputs/rules/rules.json --fail-on-gap
python scripts/parity_runner.py --old ./examples --new ./modernized/<app> --fixtures ./tests/fixtures
```

## Supported Legacy Languages
- **COBOL** (`CobolParser` — `PROGRAM-ID`, paragraphs, comments, hyphenated decimal constants)
- **MERN / JavaScript / TypeScript / Node / React** (`JavaScriptParser` — single/multi-line Express routes, Mongoose schemas/models, React components including `export default Component;`, auth guards, env vars, external integrations)
- **SQL Stored Procedures** (`db_extractor.py` — `CREATE OR REPLACE PROCEDURE/FUNCTION/PACKAGE/TRIGGER`)
- Pluggable `LegacyParser` base class in `core/parser.py` for PL/I, C#, Java, VB6

## Real-World Learnings Built In
- Never scans `.env`, `node_modules/`, `build/`, lockfiles, or docs for false-positive `TODO`/`XXX` hits.
- Catches malformed routes, enum typos, mass assignment, hardcoded credentials, and deprecated auth/ORM APIs.
- Supports backward-compatible legacy password hash fallback (`encry_password` → `bcrypt` upgrade on first sign-in).
- Enforces upgraded UI/UX & performance standards (responsive layouts, KPIs, search/filter, inline delete confirms, SSR safety, zero full-page reloads).
- Keeps generated projects cleanly isolated inside `modernized/<project-name>/{backend,frontend}` (gitignored with `.gitkeep`).

## Requirements
- Python 3.10+ (core agents use only the Python standard library)
- Your own AI IDE / LLM (Claude Code, Antigravity, Cursor, OpenCode, or GitHub Copilot)
