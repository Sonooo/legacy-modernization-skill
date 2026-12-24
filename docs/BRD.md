# Business Requirements Document (BRD)

## 1. Project Overview

**Project:** Legacy Application Modernization AI Agent  
**Purpose:** Automate the analysis, extraction, and modernization of legacy applications into a modern technology stack, ensuring no business logic is left behind.  
**Scope:** All legacy modules, stored procedures, database logic, batch jobs, and external interfaces across the enterprise application portfolio.

## 2. Business Objectives

| Objective | Success Measure |
|---|---|
| Modernize legacy applications to a supported tech stack | 100% of in-scope modules migrated |
| Preserve all business logic | Zero logic loss validated by parity tests |
| Reduce maintenance cost | Legacy runtime decommissioned |
| Enable AI-assisted development | Code generated for Claude Code, Copilot, Cursor, OpenCode, Antigravity |
| Ensure auditability | Every modern rule traces to legacy source |

## 3. In Scope

- Legacy source code inventory and parsing
- Database stored procedure, package, function, trigger extraction
- Business rule extraction with provenance
- Coverage gap analysis (no-logic-left-behind)
- Modern target architecture design
- Code generation for modern stack
- Legacy vs modern parity testing
- Business clarification questionnaire management

## 4. Out of Scope

- Data migration execution (mapping only)
- Legacy system operational support during parallel run
- User training and change management (requirements only)
- Infrastructure provisioning (design only)

## 5. Target Technology Stack

- Frontend: Next.js 14
- Backend: NestJS
- Database: PostgreSQL 15
- Authentication: OIDC / Keycloak
- Messaging: RabbitMQ
- Deployment: Docker + Kubernetes

## 6. AI-Assisted Tool Support

Generated code must be compatible with:
- Claude Code
- GitHub Copilot
- Cursor
- OpenCode
- Antigravity

## 7. Constraints

- No legacy business logic may be dropped without explicit business sign-off
- Sensitive data must not be sent to AI models without approval
- Every generated rule must cite its legacy source file and line
- Modules cannot be released until the coverage gate passes

## 8. Acceptance Criteria

- [ ] 100% of legacy artefacts inventoried
- [ ] 100% of extracted rules have source provenance
- [ ] 100% of rules have a coverage decision (covered/migrated/deprecated)
- [ ] All open business questions answered or signed off
- [ ] Parity tests pass for every released module
- [ ] Legacy runtime decommissioned after cutover
