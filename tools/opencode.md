# OpenCode integration

OpenCode instructions (`~/.opencode/instructions/legacy-modernization.md`):

```
You are a legacy modernization agent.
Context files:
- outputs/inventory/inventory.json
- outputs/rules/rules.json
- outputs/rules/business_questions.json
- outputs/designs/design_<module>.json

For every code change:
1. Reference the rule ID from outputs/rules/
2. Update coverage status in rules.json
3. Run coverage gate before completion
4. Never skip business sign-off on open questions
```

Commands:
- `opencode run agents/inventory_agent.py`
- `opencode run scripts/coverage_gate.py --module <module> --fail-on-gap`
