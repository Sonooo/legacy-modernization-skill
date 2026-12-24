# Architecture Document

## 1. 6-Stage HITL Modernization Lifecycle

```
1. Parse & Extract Logic  ──▶  InventoryAgent + RuleExtractionAgent
2. Document Legacy App    ──▶  DocumentationAgent (LEGACY_ARCHITECTURE.md, LEGACY_FUNCTIONALITIES.md)
3. Plan Modern Arch       ──▶  DesignAgent (target-stack rule mappings)
4. Create Plan Document   ──▶  PlanningAgent (MODERNIZATION_PLAN.md: architecture, design, epics, stories)
5. Client HITL Approval   ──▶  ApprovalAgent (blocks Stage 6 until approved)
6. Modernized Development ──▶  BuildAgent + CoverageAgent + ParityAgent
```

All generated application code is isolated inside `modernized/<project_name>/` with separate `backend/` and `frontend/` directories.

**Core Modernization Principle:** Business logic must remain **100% unchanged**, while **UI, UX, performance, and security** must be upgraded beyond the legacy application.

Run the full gated lifecycle with:

```bash
python scripts/run_lifecycle.py --config project.config.mern.json
python scripts/run_lifecycle.py --config project.config.mern.json --approve --by "<client-name>"
```

## 2. Core Components

| Component | Responsibility |
|---|---|
| `InventoryAgent` | Discovers legacy files, DB objects, jobs, interfaces |
| `RuleExtractionAgent` | Extracts business rules with deterministic IDs & provenance |
| `DocumentationAgent` | Generates legacy architecture & functionality docs (Stage 2) |
| `DesignAgent` | Maps legacy rules to modern stack equivalents (Stage 3) |
| `PlanningAgent` | Emits architecture, design, epics, and stories plan (Stage 4) |
| `ApprovalAgent` | Human-in-the-middle client sign-off gate (Stage 5) |
| `BuildAgent` | Generates modern code under `modernized/<project_name>/` (Stage 6) |
| `CoverageAgent` | Validates no logic is left behind; blocks release |
| `ParityAgent` | Compares legacy vs modern behaviour against shared fixtures |

## 3. Data Flow

1. Legacy source + DB scripts → Inventory JSON
2. Inventory → Rules JSON + Business Questions JSON
3. Rules + Questions → Coverage Gate (PASS/FAIL)
4. Rules → Design mappings (modern layer equivalents)
5. Design → Generated code (per AI tool target)
6. Legacy + Generated code → Parity report

## 4. Coverage Gate Requirements

A module is blocked from release unless all checks pass:
- COV-001: Every rule cites source provenance
- COV-002: Every rule has coverage status
- COV-003: No open business questions without sign-off
- COV-004: Parity tests exist for migrated rules
- COV-005: Every legacy branch accounted for

## 5. Integration Points

Each AI dev tool (Claude Code, Copilot, Cursor, OpenCode, Antigravity) reads:
- `outputs/rules/rules.json`
- `outputs/designs/design_<module>.json`
- `outputs/reports/coverage_<module>.json`
