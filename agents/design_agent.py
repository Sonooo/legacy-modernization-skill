"""Design agent.

Produces modern target architecture and module specifications from extracted
business rules, mapping each legacy rule to a modern equivalent.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .base import AgentResult, BaseAgent


class DesignAgent(BaseAgent):
    """Design modern modules, APIs, data models, and rule mappings."""

    def run(self, **kwargs) -> AgentResult:
        rules_path = Path(kwargs.get("rules", self.outputs_root / "rules" / "rules.json"))
        target_stack = kwargs.get("stack") or self.config.get("target", {})
        if isinstance(target_stack, str):
            target_stack = {**self.config.get("target", {}), "backend": target_stack}
        module = kwargs.get("module")

        if not rules_path.exists():
            raise FileNotFoundError(f"Rules not found: {rules_path}")

        rules_data = json.loads(rules_path.read_text(encoding="utf-8"))
        rules = rules_data.get("rules", [])

        # Map rules to modern equivalents
        mappings: list[dict[str, Any]] = []
        for rule in rules:
            mapping = self._map_rule_to_modern(rule, target_stack)
            mappings.append(mapping)

        design = {
            "generated_at": self._now_iso(),
            "module": module,
            "target_stack": target_stack,
            "source_rules": len(rules),
            "rule_mappings": mappings,
        }

        output_dir = self.outputs_root / "designs"
        output_dir.mkdir(parents=True, exist_ok=True)
        design_path = output_dir / f"design_{module or 'all'}.json"
        self._write_json(design_path, design)

        # Human readable summary
        lines = [f"# Modern Design - {module or 'all modules'}", ""]
        lines.append(f"Target stack: {json.dumps(target_stack)}")
        lines.append(f"Rules mapped: {len(mappings)}")
        lines.append("")
        lines.append("## Rule -> Modern mapping")
        for m in mappings:
            lines.append(f"- {m['rule_id']} ({m['rule_type']}) -> {m['modern_layer']}: {m['modern_equivalent']}")
        (output_dir / f"design_{module or 'all'}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

        return AgentResult(
            ok=True,
            agent="design_agent",
            inputs=[rules_path.as_posix()],
            outputs=[design_path.as_posix()],
            records=mappings,
        )

    def _map_rule_to_modern(self, rule: dict[str, Any], target_stack: dict[str, Any]) -> dict[str, Any]:
        rule_type = rule["type"]
        backend = target_stack.get("backend", "NestJS")
        database = target_stack.get("database", "PostgreSQL 15")

        mapping_table = {
            "calculation": (f"Service layer ({backend})", "Pure function in domain service with unit test"),
            "decision": (f"Domain service / Guard ({backend})", "Business rule service with decision table or strategy pattern"),
            "process": (f"Use case / Service ({backend})", "Application service orchestrating domain calls"),
            "data_access": (f"Repository / Entity ({database})", f"ORM repository with {database} entity"),
            "constant": ("Configuration", "Environment variable or feature flag"),
            "stored_procedure": (f"Database function or service ({database})", f"{database} function or migrated to {backend} service"),
            "db_decision": (f"Database function or service ({database})", f"{database} function or domain rule in {backend}"),
        }

        modern_layer, modern_equivalent = mapping_table.get(
            rule_type, (f"Service layer ({backend})", "To be determined during design review")
        )

        return {
            "rule_id": rule["id"],
            "rule_type": rule_type,
            "modern_layer": modern_layer,
            "modern_equivalent": modern_equivalent,
            "source_provenance": rule.get("provenance"),
            "raw_snippet": rule.get("raw_snippet", ""),
            "status": "mapped",
            "estimated_effort": "TBD",
        }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run design agent")
    parser.add_argument("--rules", default=None, help="Path to rules.json")
    parser.add_argument("--stack", default=None, help="Target stack name")
    parser.add_argument("--module", default=None, help="Module name")
    args = parser.parse_args()

    agent = DesignAgent()
    kwargs = {}
    if args.rules:
        kwargs["rules"] = args.rules
    if args.stack:
        kwargs["stack"] = args.stack
    if args.module:
        kwargs["module"] = args.module
    result = agent.run(**kwargs)
    print(f"Design agent: {'OK' if result.ok else 'FAILED'}")
    print(f"Mappings: {len(result.records)}")
    print(f"Outputs: {result.outputs}")