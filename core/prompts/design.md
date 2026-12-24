# Design Agent Prompt Template

Map every extracted legacy business rule to an explicit component in the target modern architecture.

## Requirements
- Respect the configured target stack (`frontend`, `backend`, `database`, `auth`, `messaging`).
- Preserve 100% of legacy **business logic unchanged** with original `rule_id` and `source_provenance` on every mapping.
- **Upgrade UI, UX, and performance beyond the legacy app**:
  - Clean, responsive design with intuitive navigation, KPI summaries, inline validation, confirmation prompts for destructive actions, and clear loading/empty/error states.
  - Better runtime performance (memoized filtering, non-blocking async flows, SSR-safe code splitting, proper indexing/projections on DB queries).
  - Modern security hygiene (env-based secrets, strict DTO validation, strong password hashing with backward-compatible upgrade path for existing users).
- Account for every decision branch (`IF`/`ELSE`, `EVALUATE`/`WHEN`, `CASE`).
- Keep rule-to-layer mappings concrete and testable (domain service, guard, repository, configuration, or DB function).
