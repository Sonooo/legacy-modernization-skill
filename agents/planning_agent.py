"""Planning agent (Lifecycle Stages 3 & 4).

Uses the generated legacy documentation, inventory, and rules to plan the
modernized architecture and emit a formal modernization plan document covering
architecture, design, epics, and user stories, plus an unapproved client
sign-off file for the human-in-the-loop gate (Stage 5).
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from .base import AgentResult, BaseAgent


class PlanningAgent(BaseAgent):
    """Create MODERNIZATION_PLAN.md, MODERNIZATION_PLAN.json, and client_approval.json."""

    def run(self, **kwargs: Any) -> AgentResult:
        rules_path = Path(
            kwargs.get("rules", self.outputs_root / "rules" / "rules.json")
        )
        design_path = Path(
            kwargs.get("design", self.outputs_root / "designs" / "design_all.json")
        )
        questions_path = Path(
            kwargs.get(
                "questions", self.outputs_root / "rules" / "business_questions.json"
            )
        )
        docs_dir = Path(kwargs.get("docs_dir", self.outputs_root / "docs"))

        if not rules_path.exists():
            raise FileNotFoundError(f"Rules not found: {rules_path}")

        rules_data = json.loads(rules_path.read_text(encoding="utf-8"))
        rules = rules_data.get("rules", [])
        design_data = (
            json.loads(design_path.read_text(encoding="utf-8"))
            if design_path.exists()
            else {"rule_mappings": []}
        )
        questions_data = (
            json.loads(questions_path.read_text(encoding="utf-8"))
            if questions_path.exists()
            else {"questions": []}
        )
        questions = questions_data.get("questions", [])

        target = self.config.get("target", {})
        project_name = self.config.get("project", {}).get("name", "modernized-app")
        modernized_root = self.config.get("output", {}).get(
            "modernized_dir", f"./modernized/{project_name}"
        )

        # Group rules into epics by top-level module/area
        by_module: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for rule in rules:
            src = rule.get("provenance", {}).get("source_path", "general")
            module = self._infer_module(src)
            by_module[module].append(rule)

        epics: list[dict[str, Any]] = []
        story_counter = 1
        for idx, (module, mod_rules) in enumerate(sorted(by_module.items()), start=1):
            epic_id = f"EPIC-{idx:02d}"
            stories: list[dict[str, Any]] = []
            by_type: dict[str, list[dict[str, Any]]] = defaultdict(list)
            for r in mod_rules:
                by_type[r.get("type", "other")].append(r)

            for rtype, type_rules in sorted(by_type.items()):
                stories.append(
                    {
                        "id": f"STORY-{story_counter:03d}",
                        "title": f"Migrate {len(type_rules)} {rtype.replace('_', ' ')} rule(s) in {module}",
                        "rule_ids": [r["id"] for r in type_rules],
                        "acceptance_criteria": [
                            f"All {len(type_rules)} rule(s) implemented in {modernized_root}",
                            "Source provenance preserved in code comments or mapping",
                            "Parity fixtures pass and coverage status updated to 'migrated'",
                        ],
                    }
                )
                story_counter += 1

            epics.append(
                {
                    "id": epic_id,
                    "module": module,
                    "title": f"Modernize `{module}` module",
                    "rule_count": len(mod_rules),
                    "stories": stories,
                }
            )

        plan = {
            "generated_at": self._now_iso(),
            "project_name": project_name,
            "modernized_root": modernized_root,
            "source_documents": [
                (docs_dir / "LEGACY_ARCHITECTURE.md").as_posix(),
                (docs_dir / "LEGACY_FUNCTIONALITIES.md").as_posix(),
            ],
            "target_architecture": target,
            "total_rules": len(rules),
            "design_mappings_count": len(design_data.get("rule_mappings", [])),
            "open_questions": [q["id"] for q in questions if q.get("status") == "open"],
            "epics": epics,
            "requires_client_approval": True,
        }

        plan_dir = self.outputs_root / "plan"
        plan_dir.mkdir(parents=True, exist_ok=True)
        plan_json_path = plan_dir / "MODERNIZATION_PLAN.json"
        plan_md_path = plan_dir / "MODERNIZATION_PLAN.md"
        approval_path = plan_dir / "client_approval.json"

        self._write_json(plan_json_path, plan)
        plan_md_path.write_text(self._render_plan_md(plan, questions), encoding="utf-8")

        # Do not overwrite an already-approved sign-off file
        if not approval_path.exists():
            self._write_json(
                approval_path,
                {
                    "status": "pending",
                    "approved_by": None,
                    "approved_at": None,
                    "notes": "Review MODERNIZATION_PLAN.md before running Stage 6 (build/development).",
                    "plan_path": plan_md_path.as_posix(),
                },
            )

        return AgentResult(
            ok=True,
            agent="planning_agent",
            inputs=[rules_path.as_posix(), design_path.as_posix()],
            outputs=[
                plan_json_path.as_posix(),
                plan_md_path.as_posix(),
                approval_path.as_posix(),
            ],
            records=epics,
        )

    @staticmethod
    def _infer_module(source_path: str) -> str:
        norm = source_path.replace("\\", "/")
        parts = [p for p in norm.split("/") if p]
        if len(parts) >= 2:
            filename = parts[-1].rsplit(".", 1)[0]
            if "backend" in parts and "frontend" not in parts:
                return f"backend/{filename}"
            if "frontend" in parts:
                return f"frontend/{filename}"
        return parts[-1].rsplit(".", 1)[0] if parts else "general"

    @staticmethod
    def _render_plan_md(
        plan: dict[str, Any], questions: list[dict[str, Any]]
    ) -> str:
        target = plan["target_architecture"]
        lines = [
            f"# Modernization Plan — {plan['project_name']}",
            "",
            f"- **Generated:** {plan['generated_at']}",
            f"- **Modernized Output Folder:** `{plan['modernized_root']}` (`backend/` + `frontend/`)",
            f"- **Total Rules Scoped:** {plan['total_rules']}",
            f"- **Open Business Questions:** {len(plan['open_questions'])}",
            f"- **Client Approval Required (Stage 5 HITL):** Yes",
            "",
            "## 1. Target Architecture",
            "",
            "| Layer | Choice |",
            "|---|---|",
        ]
        for k, v in target.items():
            lines.append(f"| {k.title()} | {v} |")

        lines.extend([
            "",
            "```mermaid",
            "flowchart LR",
            '  FE["Next.js / Frontend"] --> API["Modernized Backend API"]',
            '  API --> DB["Target Database"]',
            '  API --> Auth["Auth / JWT"]',
            '  API --> Ext["External Integrations"]',
            "```",
            "",
            "## 2. Design Principles",
            "- Preserve 100% of extracted business rules with source provenance (`RULE-*`) — business logic must remain unchanged.",
            "- **Elevate UI, UX, and performance beyond legacy**: modern responsive layouts, clear loading/empty/error states, inline validation, KPI dashboards, debounced/memoized filtering, SSR-safe hydration, and fast API responses.",
            "- Fix legacy security issues (env-based secrets, strict DTO whitelists, bcrypt/argon2 with transparent legacy hash upgrade, CORS allowlists).",
            "- Keep both `backend/` and `frontend/` isolated inside `modernized/<project_name>/`.",
            "- Block production release until Coverage Gate (`COV-001`–`COV-005`) and Parity tests pass.",
            "",
            "## 3. Epics & User Stories",
            "",
        ])

        for epic in plan["epics"]:
            lines.append(f"### {epic['id']}: {epic['title']} ({epic['rule_count']} rules)")
            lines.append("")
            for story in epic["stories"]:
                lines.append(f"- **{story['id']}** — {story['title']}")
                for ac in story["acceptance_criteria"]:
                    lines.append(f"  - [ ] {ac}")
            lines.append("")

        if questions:
            lines.append("## 4. Business Questions Requiring Confirmation")
            lines.append("")
            for q in questions:
                lines.append(f"- **{q['id']}** [{q.get('status', 'open').upper()}]: {q['question']}")
            lines.append("")

        lines.extend([
            "## 5. Client Approval Gate (Human-in-the-Middle)",
            "",
            "Approve this plan to unlock Stage 6 (modernized code development):",
            "",
            "```bash",
            "python -m agents.approval_agent --approve --by \"<client-name>\" --notes \"Approved architecture, epics, and stories\"",
            "```",
            "",
        ])
        return "\n".join(lines)
