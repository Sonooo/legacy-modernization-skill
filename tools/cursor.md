# Cursor integration

Add to Cursor project rules (`.cursorrules`):

```
- Before editing any module, read outputs/rules/rules.json and outputs/designs/design_<module>.json
- Every generated function must include a comment with its rule ID and source file:line
- Run the coverage gate after changes:
  python scripts/coverage_gate.py --rules ./outputs/rules/rules.json --module <module> --fail-on-gap
- If legacy intent is unclear, add a question to outputs/rules/business_questions.md instead of guessing
```

Cursor Commands:
- `/modernize` - runs the agent pipeline for the selected module
- `/coverage-check` - runs the coverage gate for the current module
