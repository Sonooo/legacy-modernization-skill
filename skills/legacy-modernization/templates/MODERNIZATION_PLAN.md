# Modernization Plan — <Project Name>

- **Generated:** <ISO Timestamp>
- **Modernized Output Folder:** `./modernized/<project-name>` (`backend/` + `frontend/`)
- **Total Rules Scoped:** <N>
- **Open Business Questions:** <M>
- **Client Approval Required (Stage 5 HITL):** Yes

## 1. Target Architecture
| Layer | Choice |
|---|---|
| Frontend | |
| Backend | |
| Database | |
| Auth | |
| Messaging | |
| Deployment | |

## 2. Design Principles
- Keep **100% of legacy business logic unchanged** with `RULE-*` provenance.
- **Elevate UI, UX, performance, and security** beyond the legacy application.
- Isolate `backend/` and `frontend/` inside `modernized/<project-name>/`.
- Block release until `COV-001`–`COV-005` and Parity checks pass.

## 3. Epics & User Stories
### EPIC-01: <Module>
- **STORY-001**: <Summary>
  - [ ] Implemented with source provenance
  - [ ] UI/UX & security upgraded
  - [ ] Parity fixture passes and rule marked `migrated`

## 4. Business Questions Requiring Confirmation
- **Q-xxxx**: <Question>

## 5. Client Approval Gate (Human-in-the-Middle)
```bash
python -m agents.approval_agent --approve --by "<client-name>" --notes "Approved"
```
