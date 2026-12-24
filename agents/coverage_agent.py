"""Coverage agent.

Validates that no legacy logic is left behind. Blocks module release until:
- every artefact is inventoried
- every rule cites source provenance
- every branch is accounted for in the modern design
- open business questions are answered or signed off
- parity tests exist (when required)

Outputs a coverage report and a pass/fail gate decision.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .base import AgentResult, BaseAgent


class CoverageAgent(BaseAgent):
    """Run the no-logic-left-behind coverage gate for a module or the whole project."""

    def run(self, **kwargs) -> AgentResult:
        rules_path = Path(kwargs.get("rules", self.outputs_root / "rules" / "rules.json"))
        questions_path = Path(kwargs.get("questions", self.outputs_root / "rules" / "business_questions.json"))
        module = kwargs.get("module")
        fail_on_gap = kwargs.get("fail_on_gap", True)
        require_parity = kwargs.get("require_parity", self.config.get("coverage", {}).get("require_parity_tests", True))

        if not rules_path.exists():
            raise FileNotFoundError(f"Rules not found: {rules_path}")

        rules_data = json.loads(rules_path.read_text(encoding="utf-8"))
        rules = rules_data.get("rules", [])

        if module:
            mod_lower = module.lower()
            rules = [
                r
                for r in rules
                if not r.get("provenance", {}).get("source_path")
                or mod_lower in r.get("provenance", {}).get("source_path", "").lower()
                or mod_lower in (r.get("provenance", {}).get("object_name") or "").lower()
                or mod_lower == (r.get("module") or "").lower()
            ]

        questions_data = {}
        if questions_path.exists():
            questions_data = json.loads(questions_path.read_text(encoding="utf-8"))
        questions = questions_data.get("questions", [])

        coverage_cfg = self.config.get("coverage", {})
        require_citation = coverage_cfg.get("require_source_citation", True)
        require_signoff = coverage_cfg.get("require_business_signoff", True)
        require_branch = coverage_cfg.get("require_branch_accounting", True)
        require_parity = kwargs.get(
            "require_parity", coverage_cfg.get("require_parity_tests", True)
        )

        # Optional design file for branch accounting
        design_path = Path(
            kwargs.get(
                "design",
                self.outputs_root / "designs" / f"design_{module or 'all'}.json",
            )
        )
        design_data = (
            json.loads(design_path.read_text(encoding="utf-8"))
            if design_path.exists()
            else None
        )

        # --- Checks ---
        checks: list[dict[str, Any]] = []

        # 1. Every rule has provenance
        missing_provenance = [
            r for r in rules if not r.get("provenance", {}).get("source_path")
        ]
        checks.append({
            "id": "COV-001",
            "name": "Every rule cites source provenance",
            "passed": (not require_citation) or len(missing_provenance) == 0,
            "total": len(rules),
            "failed": len(missing_provenance),
            "details": [r["id"] for r in missing_provenance],
        })

        # 2. Every rule has a coverage status
        not_covered = [
            r
            for r in rules
            if r.get("coverage_status") not in ("covered", "migrated", "deprecated")
        ]
        checks.append({
            "id": "COV-002",
            "name": "Every rule has a coverage decision (covered/migrated/deprecated)",
            "passed": len(not_covered) == 0,
            "total": len(rules),
            "failed": len(not_covered),
            "details": [r["id"] for r in not_covered],
        })

        # 3. No open questions (if required)
        open_questions = [q for q in questions if q.get("status") == "open"]
        checks.append({
            "id": "COV-003",
            "name": "No open business questions without sign-off",
            "passed": (not require_signoff) or len(open_questions) == 0,
            "total": len(questions),
            "failed": len(open_questions),
            "details": [q["id"] for q in open_questions],
        })

        # 4. Parity tests present (if required)
        parity_missing_ids = self._check_parity_tests(
            module, rules, tests_dir=kwargs.get("tests_dir")
        )
        checks.append({
            "id": "COV-004",
            "name": "Parity tests exist for migrated rules",
            "passed": (not require_parity) or len(parity_missing_ids) == 0,
            "total": len(rules),
            "failed": len(parity_missing_ids),
            "details": parity_missing_ids,
        })

        # 5. Branch accounting against modern design
        branch_gaps = self._check_branch_accounting(rules, design_data)
        checks.append({
            "id": "COV-005",
            "name": "Every legacy branch accounted for in modern design",
            "passed": (not require_branch) or len(branch_gaps) == 0,
            "total": len([r for r in rules if r.get("type") in ("decision", "db_decision")]),
            "failed": len(branch_gaps),
            "details": branch_gaps,
        })

        # --- Gate decision ---
        failed_checks = [c for c in checks if not c["passed"]]
        gate_passed = len(failed_checks) == 0

        report = {
            "generated_at": self._now_iso(),
            "module": module,
            "gate_passed": gate_passed,
            "total_rules": len(rules),
            "total_questions": len(questions),
            "open_questions": len(open_questions),
            "checks": checks,
            "decision": "RELEASE" if gate_passed else "BLOCK",
        }

        output_dir = self.outputs_root / "reports"
        output_dir.mkdir(parents=True, exist_ok=True)
        report_path = output_dir / f"coverage_{module or 'all'}.json"
        self._write_json(report_path, report)

        # Human readable
        lines = [f"# Coverage Gate Report - {module or 'all modules'}", ""]
        lines.append(f"Decision: **{report['decision']}**")
        lines.append(f"Gate passed: {gate_passed}")
        lines.append(f"Total rules: {len(rules)}")
        lines.append(f"Open questions: {len(open_questions)}")
        lines.append("")
        lines.append("## Checks")
        for c in checks:
            status = "PASS" if c["passed"] else "FAIL"
            lines.append(f"- [{status}] {c['id']} - {c['name']} ({c['failed']}/{c['total']} failed)")
            if c["details"]:
                for d in c["details"][:10]:
                    lines.append(f"    - {d}")
        (output_dir / f"coverage_{module or 'all'}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

        return AgentResult(
            ok=gate_passed,
            agent="coverage_agent",
            inputs=[rules_path.as_posix(), questions_path.as_posix()],
            outputs=[report_path.as_posix()],
            records=rules,
            questions=open_questions,
            errors=[] if gate_passed else [f"Gate failed: {len(failed_checks)} check(s) not passed"],
            metadata={"report": report},
        )

    def _check_parity_tests(
        self,
        module: str | None,
        rules: list[dict[str, Any]],
        tests_dir: str | Path | None = None,
    ) -> list[str]:
        """Scan tests/ for parity coverage of migrated rules (returns missing rule IDs)."""
        migrated_rules = [
            r for r in rules if r.get("coverage_status") == "migrated"
        ]
        if not migrated_rules:
            return []

        search_root = Path(tests_dir) if tests_dir else self.project_root / "tests"
        corpus = ""
        if search_root.exists():
            for test_file in search_root.rglob("*"):
                if test_file.is_file() and test_file.suffix in {".py", ".json", ".ts", ".js"}:
                    corpus += test_file.read_text(encoding="utf-8", errors="replace") + "\n"

        missing = [
            r["id"] for r in migrated_rules if r["id"] not in corpus
        ]
        return missing

    def _check_branch_accounting(
        self,
        rules: list[dict[str, Any]],
        design_data: dict[str, Any] | None = None,
    ) -> list[str]:
        """Verify every decision/db_decision rule has a modern equivalent or design mapping."""
        decision_rules = [
            r for r in rules if r.get("type") in ("decision", "db_decision")
        ]
        if not decision_rules:
            return []

        mapped_ids: set[str] = set()
        if design_data:
            for mapping in design_data.get("rule_mappings", []):
                if mapping.get("modern_equivalent"):
                    mapped_ids.add(mapping["rule_id"])

        gaps: list[str] = []
        for rule in decision_rules:
            if rule.get("coverage_status") == "deprecated":
                continue
            if rule.get("modern_equivalent") or rule["id"] in mapped_ids:
                continue
            gaps.append(rule["id"])
        return gaps


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run coverage agent")
    parser.add_argument("--rules", default=None, help="Path to rules.json")
    parser.add_argument("--questions", default=None, help="Path to business_questions.json")
    parser.add_argument("--module", default=None, help="Module name")
    parser.add_argument("--fail-on-gap", action="store_true", help="Fail on gap")
    args = parser.parse_args()

    agent = CoverageAgent()
    kwargs = {}
    if args.rules:
        kwargs["rules"] = args.rules
    if args.questions:
        kwargs["questions"] = args.questions
    if args.module:
        kwargs["module"] = args.module
    kwargs["fail_on_gap"] = args.fail_on_gap
    result = agent.run(**kwargs)
    print(f"Coverage agent: {'OK' if result.ok else 'FAILED'}")
    print(f"Errors: {result.errors}")
    print(f"Outputs: {result.outputs}")
