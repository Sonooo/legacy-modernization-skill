# 6-Stage HITL Modernization Lifecycle

| Stage | Goal | Agent / Tool | Required Output | Exit Gate |
|---|---|---|---|---|
| **1. Parse & Extract** | Discover every legacy artefact and extract deterministic rules | `InventoryAgent`, `RuleExtractionAgent` | `outputs/inventory/inventory.json`, `outputs/rules/rules.json`, `business_questions.json` | Zero unreadable path errors; `.env` excluded |
| **2. Document Legacy** | Produce human-readable architecture & functionality docs | `DocumentationAgent` | `LEGACY_ARCHITECTURE.md`, `LEGACY_FUNCTIONALITIES.md` | All routes, models, components, and bugs listed |
| **3. Plan Modern Arch** | Map every legacy rule to target stack layers | `DesignAgent` | `outputs/designs/design_all.json` | Target stack + DB compatibility confirmed |
| **4. Plan Document** | Turn design into architecture, design, epics, and stories | `PlanningAgent` | `MODERNIZATION_PLAN.md`, `MODERNIZATION_PLAN.json`, `client_approval.json` | All open business questions surfaced |
| **5. Client HITL Gate** | Human-in-the-Middle review & sign-off | `ApprovalAgent` | `client_approval.json` (`status: "approved"`) | **HARD STOP** until explicitly approved |
| **6. Develop & Verify** | Build modernized app, upgrade UI/UX/perf, verify parity | `BuildAgent`, `CoverageAgent`, `ParityAgent` | `modernized/<app>/{backend,frontend}`, `coverage_all.md`, `parity.json` | `COV-001`–`COV-005` PASS (`RELEASE`) + parity pass |

## Guardrails
- Never skip Stage 5 (Client HITL Approval).
- Never mutate or silently drop legacy business rules without explicit SME sign-off.
- Always keep generated project code inside `modernized/<project-name>/{backend,frontend}`.
- Always verify live CORS origins and role-gated views (e.g., Admin Dashboard for `role === 1`) after deployment.
