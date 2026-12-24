"""Documentation agent (Lifecycle Stage 2).

Reads inventory and extracted business rules to produce structured legacy
architecture and functionality documentation used as the basis for planning
the modernized application.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from .base import AgentResult, BaseAgent


class DocumentationAgent(BaseAgent):
    """Generate LEGACY_ARCHITECTURE.md and LEGACY_FUNCTIONALITIES.md."""

    def run(self, **kwargs: Any) -> AgentResult:
        inventory_path = Path(
            kwargs.get("inventory", self.outputs_root / "inventory" / "inventory.json")
        )
        rules_path = Path(
            kwargs.get("rules", self.outputs_root / "rules" / "rules.json")
        )
        questions_path = Path(
            kwargs.get(
                "questions", self.outputs_root / "rules" / "business_questions.json"
            )
        )

        if not inventory_path.exists():
            raise FileNotFoundError(f"Inventory not found: {inventory_path}")
        if not rules_path.exists():
            raise FileNotFoundError(f"Rules not found: {rules_path}")

        inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
        rules_data = json.loads(rules_path.read_text(encoding="utf-8"))
        questions_data = (
            json.loads(questions_path.read_text(encoding="utf-8"))
            if questions_path.exists()
            else {"questions": []}
        )

        artefacts = inventory.get("artefacts", [])
        rules = rules_data.get("rules", [])
        questions = questions_data.get("questions", [])

        docs_dir = self.outputs_root / "docs"
        docs_dir.mkdir(parents=True, exist_ok=True)

        arch_md = self._build_architecture_doc(inventory, artefacts, rules)
        func_md = self._build_functionalities_doc(rules, questions)

        arch_path = docs_dir / "LEGACY_ARCHITECTURE.md"
        func_path = docs_dir / "LEGACY_FUNCTIONALITIES.md"
        arch_path.write_text(arch_md, encoding="utf-8")
        func_path.write_text(func_md, encoding="utf-8")

        summary = {
            "generated_at": self._now_iso(),
            "total_artefacts": len(artefacts),
            "total_rules": len(rules),
            "open_questions": sum(1 for q in questions if q.get("status") == "open"),
            "documents": [arch_path.as_posix(), func_path.as_posix()],
        }
        self._write_json(docs_dir / "documentation_summary.json", summary)

        return AgentResult(
            ok=True,
            agent="documentation_agent",
            inputs=[inventory_path.as_posix(), rules_path.as_posix()],
            outputs=[arch_path.as_posix(), func_path.as_posix()],
            records=[summary],
        )

    def _build_architecture_doc(
        self,
        inventory: dict[str, Any],
        artefacts: list[dict[str, Any]],
        rules: list[dict[str, Any]],
    ) -> str:
        project_name = self.config.get("project", {}).get("name", "legacy-project")
        legacy_lang = inventory.get("legacy_language") or "unknown"
        legacy_db = inventory.get("database") or "unknown"

        obj_counts: Counter[str] = Counter()
        routes: list[str] = []
        models: list[str] = []
        components: list[str] = []
        env_vars: set[str] = set()

        for art in artefacts:
            for obj in art.get("objects", []):
                otype = obj.get("type", "unknown")
                obj_counts[otype] += 1
                if otype == "route":
                    routes.append(f"- `{obj['name']}` ({art['path']}:{obj.get('line_start')})")
                elif otype in ("model", "database_object", "program"):
                    models.append(f"- `{obj['name']}` ({art['path']}:{obj.get('line_start')})")
                elif otype == "component":
                    components.append(f"- `{obj['name']}` ({art['path']}:{obj.get('line_start')})")

        for rule in rules:
            prov = rule.get("provenance", {})
            if prov.get("object_type") == "env" and prov.get("object_name"):
                env_vars.add(prov["object_name"])

        lines = [
            f"# Legacy Architecture — {project_name}",
            "",
            f"- **Generated:** {self._now_iso()}",
            f"- **Legacy Language/Stack:** {legacy_lang}",
            f"- **Database:** {legacy_db}",
            f"- **Total Artefacts:** {len(artefacts)}",
            f"- **Total Extracted Rules:** {len(rules)}",
            "",
            "## Detected Objects Summary",
            "",
        ]
        for otype, count in sorted(obj_counts.items()):
            lines.append(f"- `{otype}`: {count}")
        if not obj_counts:
            lines.append("- None detected")

        lines.extend([
            "",
            "## High-Level Architecture",
            "",
            "```mermaid",
            "flowchart LR",
            '  Client["Frontend / Client"] --> API["Legacy API / Logic"]',
            f'  API --> DB["{legacy_db}"]',
            '  API --> Ext["External Services"]',
            "```",
            "",
            "## Routes / Entrypoints",
            "",
            *(routes or ["- None detected"]),
            "",
            "## Data Models / Top-Level Objects",
            "",
            *(models or ["- None detected"]),
            "",
            "## UI Components",
            "",
            *(components or ["- None detected"]),
            "",
            "## Environment Configuration References",
            "",
            *([f"- `{v}`" for v in sorted(env_vars)] or ["- None detected"]),
            "",
        ])
        return "\n".join(lines)

    def _build_functionalities_doc(
        self,
        rules: list[dict[str, Any]],
        questions: list[dict[str, Any]],
    ) -> str:
        project_name = self.config.get("project", {}).get("name", "legacy-project")
        grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for r in rules:
            grouped[r.get("type", "other")].append(r)

        lines = [
            f"# Legacy Functionalities & Business Rules — {project_name}",
            "",
            f"- **Generated:** {self._now_iso()}",
            f"- **Total Rules:** {len(rules)}",
            f"- **Open Clarification Questions:** {sum(1 for q in questions if q.get('status') == 'open')}",
            "",
        ]

        for rtype in sorted(grouped.keys()):
            items = grouped[rtype]
            lines.append(f"## {rtype.replace('_', ' ').title()} ({len(items)})")
            lines.append("")
            for r in items[:40]:
                prov = r.get("provenance", {})
                loc = f"{prov.get('source_path', 'unknown')}:{prov.get('line_start', '?')}"
                snippet = (r.get("raw_snippet") or "").replace("`", "'")
                lines.append(f"- **{r['id']}** (`{loc}`): `{snippet}`")
            if len(items) > 40:
                lines.append(f"- _...and {len(items) - 40} more (see `outputs/rules/rules.json`)_")
            lines.append("")

        if questions:
            lines.append("## Open Business Clarification Questions")
            lines.append("")
            for q in questions:
                lines.append(f"- **{q['id']}** [{q.get('status', 'open').upper()}]: {q['question']} (`{q.get('context', '')}`)")
            lines.append("")

        return "\n".join(lines)
