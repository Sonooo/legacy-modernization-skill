# GitHub Copilot integration

Copilot Chat instructions for legacy modernization:

```
/modernize-module <module-name>
  1. Read outputs/inventory/inventory.json to understand legacy scope
  2. Read outputs/rules/rules.json for extracted business rules
  3. For each rule, generate modern code referencing the rule ID
  4. Run coverage gate before marking complete:
     python scripts/coverage_gate.py --rules ./outputs/rules/rules.json --module <module> --fail-on-gap
```

Add to `.github/copilot-instructions.md`:

```
When modernizing legacy code, follow the rule catalogue in outputs/rules/.
Never rewrite business logic without a source rule ID. Surface unclear legacy
intent as business questions in outputs/rules/business_questions.md.
```
