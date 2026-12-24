# Epic User Stories

## Epic 1: Legacy Discovery & Inventory

**Goal:** Discover and catalogue 100% of legacy artefacts that must be modernized.

### User Story 1.1 — Inventory Legacy Source Code
As a modernization lead, I want every legacy source file inventoried so that no module is missed.

**Acceptance Criteria:**
- All source files under configured paths are listed
- Each file records size, line count, encoding, and object count
- Errors for unreadable files are captured

### User Story 1.2 — Inventory Database Objects
As a DBA, I want every stored procedure, package, function, trigger, and job inventoried so that database logic is not overlooked.

**Acceptance Criteria:**
- Each DB object records name, type, line start, and source path
- Objects are linked to their containing script file

## Epic 2: Business Rule Extraction

**Goal:** Extract every business rule from legacy code and database procedures with full traceability.

### User Story 2.1 — Extract Calculation Rules
As a business analyst, I want every arithmetic and MOVE operation extracted as a rule so calculations are preserved.

**Acceptance Criteria:**
- Each rule has a unique ID, type, description, raw snippet, and provenance
- Provenance includes source file and line number

### User Story 2.2 — Extract Decision Rules
As a business analyst, I want every IF/EVALUATE/CASE conditional extracted so business decisions are preserved.

**Acceptance Criteria:**
- Decision rules record the condition and branches
- Missing ELSE/WHEN-OTHER paths are flagged

### User Story 2.3 — Extract Stored Procedure Logic
As a DBA, I want business logic inside stored procedures extracted so database rules are not lost.

**Acceptance Criteria:**
- Each procedure's internal conditionals and calculations are rules
- Rules link to the procedure name and line

### User Story 2.4 — Surface Business Questions
As a product owner, I want unclear legacy intent surfaced as questions so we don't guess.

**Acceptance Criteria:**
- Unclear lines create questions with context
- Questions track status (open/answered) and answerer

## Epic 3: Coverage Validation

**Goal:** Prove no legacy logic is left behind before any module is released.

### User Story 3.1 — Coverage Gate
As a release manager, I want a gate that blocks module release until all coverage checks pass.

**Acceptance Criteria:**
- Gate fails if any rule lacks provenance
- Gate fails if any rule lacks coverage status
- Gate fails if open questions exist without sign-off
- Gate passes only when all checks are green

### User Story 3.2 — Branch Accounting
As a tester, I want every legacy branch (IF/ELSE, WHEN/OTHER) accounted for in the modern design.

**Acceptance Criteria:**
- Each branch maps to a modern equivalent or explicit deprecation
- Unmapped branches fail the gate

## Epic 4: Modern Design & Code Generation

**Goal:** Design and generate modern code aligned to extracted business rules.

### User Story 4.1 — Rule-to-Modern Mapping
As an architect, I want every legacy rule mapped to a modern layer equivalent.

**Acceptance Criteria:**
- Each rule maps to a modern layer (service, repository, controller, config)
- Each mapping records estimated effort

### User Story 4.2 — Generate Code for AI Tools
As a developer, I want generated code that works in Claude Code, Copilot, Cursor, OpenCode, and Antigravity.

**Acceptance Criteria:**
- Generated code references rule ID and source provenance
- Code compiles in the target stack
- Output is organized per AI tool

### User Story 4.3 — Business Sign-off
As a business stakeholder, I want to review and sign off on rule mappings before code generation.

**Acceptance Criteria:**
- Sign-off is recorded per module
- Unsigned modules cannot proceed to build

## Epic 5: Parity & Release

**Goal:** Validate modern behaviour matches legacy before cutover.

### User Story 5.1 — Parity Testing
As a QA lead, I want old-vs-new parity reports for every module.

**Acceptance Criteria:**
- Shared fixtures run against legacy and modern implementations
- Mismatches are documented and resolved
- Report feeds the coverage gate

### User Story 5.2 — Release Pack
As a release manager, I want a release pack containing inventory, rules, design, code, parity report, and sign-offs.

**Acceptance Criteria:**
- Release pack is versioned
- All artefacts are included
- Pack is auditable for compliance
