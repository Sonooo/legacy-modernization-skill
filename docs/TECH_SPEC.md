# Technical Specification

## 1. Inputs (Starting the Agent)

To start the modernization agent, the following inputs are required:

| Input | Description | Source |
|---|---|---|
| Legacy source code | COBOL/PL/I/C#/Java/etc. source files | File system or SCM |
| Database scripts | Stored procedures, packages, functions, triggers, jobs | SQL files or DB export |
| Project configuration | `project.config.json` with language, DB, target stack | Created by user |
| Target stack definition | Frontend, backend, database, auth, messaging, deployment | project.config.json |
| Module scope | Which modules are in scope for this release | Business/stakeholder |
| Business expert | Named SME for clarification questions | Stakeholder assignment |
| AI tool approval | Approval to send legacy code to AI models | Security/compliance |

**Sensitive data:** Paths containing PII or credentials must be listed in `sensitive_data_paths` and excluded from AI tool context.

## 2. Agent Workflow (Step-by-Step)

### Step 1: Configure
1. Copy `project.config.json.example` to `project.config.json`
2. Set legacy language, database, source paths, DB script paths
3. Set target stack (frontend, backend, database, etc.)
4. Enable AI tools to integrate with

### Step 2: Inventory (InventoryAgent)
1. Scan all source paths for legacy files
2. Scan all DB script paths for database objects
3. Detect top-level objects (paragraphs, procedures, packages)
4. Output `outputs/inventory/inventory.json` and `SUMMARY.md`

### Step 3: Rule Extraction (RuleExtractionAgent)
1. Read inventory from Step 2
2. For each artefact, extract business rules:
   - Calculation rules (MOVE, COMPUTE, arithmetic)
   - Decision rules (IF, EVALUATE, WHEN, CASE)
   - Process rules (PERFORM, CALL)
   - Data access rules (SQL, INSERT, UPDATE, DELETE, SELECT)
   - Constant rules (hardcoded business values)
   - Stored procedure rules
3. Surface business questions for unclear intent
4. Output `outputs/rules/rules.json` and `business_questions.json`

### Step 4: Coverage Gate (CoverageAgent)
1. Validate every rule has source provenance
2. Validate every rule has coverage status
3. Validate no open questions without sign-off
4. Validate branch accounting
5. Output `outputs/reports/coverage_<module>.json` (PASS/FAIL)

### Step 5: Design (DesignAgent)
1. Read rules from Step 3
2. Map each rule to a modern layer equivalent
3. Output `outputs/designs/design_<module>.json`

### Step 6: Build (BuildAgent)
1. Read design from Step 5
2. Generate modern code per target stack
3. Output code to `outputs/code/<ai_tool>/`
4. Record build metadata

### Step 7: Parity (ParityAgent)
1. Execute legacy and modern implementations against shared fixtures
2. Compare outputs
3. Output `outputs/reports/parity.json`

## 3. Outputs (From the Agent)

| Output | Description | Location |
|---|---|---|
| Inventory JSON | All discovered legacy artefacts | `outputs/inventory/inventory.json` |
| Inventory Summary | Human-readable inventory | `outputs/inventory/SUMMARY.md` |
| Rules JSON | All extracted business rules | `outputs/rules/rules.json` |
| Business Questions | Unclear legacy intent questions | `outputs/rules/business_questions.json` |
| Coverage Report | Gate pass/fail decision | `outputs/reports/coverage_<module>.json` |
| Design JSON | Rule-to-modern mappings | `outputs/designs/design_<module>.json` |
| Generated Code | Modern code per AI tool | `outputs/code/<ai_tool>/` |
| Parity Report | Old-vs-new comparison | `outputs/reports/parity.json` |
| Build Record | Metadata on generated code | `outputs/code/<ai_tool>/build_record.json` |

## 4. AI Tool Integrations

| Tool | Integration File | How It Works |
|---|---|---|
| Claude Code | `tools/claude_code.md` | Standing instructions in CLAUDE.md |
| GitHub Copilot | `tools/github_copilot.md` | Copilot Chat instructions |
| Cursor | `tools/cursor.md` | `.cursorrules` project rules |
| OpenCode | `tools/opencode.md` | Instruction file + commands |
| Antigravity | `tools/antigravity.md` | Project instructions |

Each tool reads the same rule catalogue and design outputs so generated code is consistent across tools.

## 5. Coverage Gate (No Logic Left Behind)

A module cannot be released until all checks pass:

- **COV-001:** Every rule cites source provenance (file + line)
- **COV-002:** Every rule has coverage status (covered/migrated/deprecated)
- **COV-003:** No open business questions without sign-off
- **COV-004:** Parity tests exist for migrated rules
- **COV-005:** Every legacy branch accounted for in modern design

Gate decision: `RELEASE` (all pass) or `BLOCK` (any fail).

## 6. Core Libraries

| Library | Purpose |
|---|---|
| `core/parser.py` | Pluggable legacy language parsers (stub; implement per language) |
| `core/db_extractor.py` | Database object extraction from SQL scripts |
| `core/rule_store.py` | In-memory/file-backed rule catalogue with coverage status |
| `agents/base.py` | Base agent contract (inputs, outputs, provenance) |

## 7. Scripts

| Script | Purpose |
|---|---|
| `scripts/bootstrap.py` | Create project structure + sample legacy artefacts |
| `scripts/coverage_gate.py` | CLI coverage gate (PASS/FAIL + exit code) |
| `scripts/parity_runner.py` | Old-vs-new parity test runner stub |

## 8. Tests

| Test File | Coverage |
|---|---|
| `tests/test_coverage_gate.py` | Gate fails on missing provenance; passes when all rules valid |
| `tests/test_rule_extraction.py` | Extraction creates rules with provenance from COBOL |

## 9. Extensibility Points

- Implement a real parser in `core/parser.py` for each legacy language
- Implement real parity execution in `scripts/parity_runner.py`
- Extend `RuleExtractionAgent._extract_rules_from_text` with language-specific patterns
- Add additional coverage checks in `CoverageAgent`

## 10. What Still Needs Building

| Item | Status |
|---|---|
| Real COBOL/PL/I/C#/Java parsers | Stub only |
| Database dialect extractors (PL/SQL, T-SQL, Db2) | Basic regex only |
| Parity test execution engine | Stub only |
| Data reconciliation (legacy vs modern data) | Not started |
| MCP server for AI tool integration | Not started |
| Web UI for business question review | Not started |
| CI/CD pipeline integration | Not started |
