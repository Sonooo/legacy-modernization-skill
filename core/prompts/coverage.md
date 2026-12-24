# Coverage Gate Agent Prompt Template

Validate that no legacy business logic is left behind before allowing a module to release.

## Gate Checks
- `COV-001`: Every rule cites source provenance (`source_path` and line).
- `COV-002`: Every rule has an explicit coverage decision (`covered`, `migrated`, or `deprecated`).
- `COV-003`: Zero open business questions without SME sign-off.
- `COV-004`: Parity tests exist for every migrated rule.
- `COV-005`: Every legacy branch (`decision` / `db_decision`) is accounted for in the modern design.

Output `RELEASE` only when all required checks pass; otherwise output `BLOCK` with concrete rule IDs.
