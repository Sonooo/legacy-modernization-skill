# Antigravity integration

Antigravity instructions for legacy modernization:

```
Project: legacy-modernization-agent
Inputs: outputs/inventory/, outputs/rules/, outputs/designs/
Gate: scripts/coverage_gate.py --rules ./outputs/rules/rules.json --module <module> --fail-on-gap

Rule: no business logic is written or modified without a traceable rule ID and
source provenance. Unclear legacy intent is escalated as a business question,
not silently rewritten.
```
