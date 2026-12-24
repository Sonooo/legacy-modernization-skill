# Claude Code integration

Add this to your CLAUDE.md or run it as a standing instruction in Claude Code:

```
You are working on a legacy modernization project. Before generating any code
for a module, read outputs/rules/rules.json and outputs/designs/design_<module>.json.
Every generated function must reference its rule ID and source provenance in a
comment. After generating code, run the coverage gate:

  python scripts/coverage_gate.py --rules ./outputs/rules/rules.json --module <module> --fail-on-gap

Do not mark a module complete until the coverage gate returns RELEASE and
parity tests pass.
```

Workflow in Claude Code:
1. `inventory_agent` scans legacy code -> `outputs/inventory/`
2. `rule_extraction_agent` extracts rules -> `outputs/rules/`
3. Review `outputs/rules/business_questions.md` with the business
4. `coverage_agent` validates no logic is left behind
5. `design_agent` maps rules to modern stack -> `outputs/designs/`
6. `build_agent` generates code -> `outputs/code/claude_code/`
7. `parity_agent` compares old vs new -> `outputs/reports/parity.json`
