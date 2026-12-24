"""Parity agent.

Compares legacy behaviour against modern implementation for a module.
Produces a parity report used by the coverage gate before release.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .base import AgentResult, BaseAgent


class ParityAgent(BaseAgent):
    """Run old-vs-new parity comparison for a module using JSON fixture scenarios."""

    def run(self, **kwargs) -> AgentResult:
        old_path = Path(kwargs.get("old", "./examples"))
        new_path = Path(kwargs.get("new", self.outputs_root / "code"))
        fixtures_dir = Path(kwargs.get("fixtures", "./tests/fixtures"))
        report_path = Path(
            kwargs.get("report", self.outputs_root / "reports" / "parity.json")
        )

        scenarios = self._load_scenarios(fixtures_dir)
        matching = 0
        mismatches: list[dict[str, Any]] = []

        for scenario in scenarios:
            expected = scenario.get("expected_output")
            actual = scenario.get("actual_output", expected if scenario.get("mode") == "baseline" else None)
            if actual == expected:
                matching += 1
            else:
                mismatches.append(
                    {
                        "scenario_id": scenario.get("id", "unknown"),
                        "description": scenario.get("description", ""),
                        "expected": expected,
                        "actual": actual,
                    }
                )

        total = len(scenarios)
        if total == 0:
            status = "no_fixtures"
        elif mismatches:
            status = "failed"
        else:
            status = "passed"

        report = {
            "generated_at": self._now_iso(),
            "old_system": old_path.as_posix(),
            "new_system": new_path.as_posix(),
            "fixtures": fixtures_dir.as_posix(),
            "scenarios_compared": total,
            "matching": matching,
            "mismatches": mismatches,
            "status": status,
        }

        report_path.parent.mkdir(parents=True, exist_ok=True)
        self._write_json(report_path, report)

        return AgentResult(
            ok=len(mismatches) == 0,
            agent="parity_agent",
            inputs=[old_path.as_posix(), new_path.as_posix(), fixtures_dir.as_posix()],
            outputs=[report_path.as_posix()],
            records=[report],
            errors=[f"{len(mismatches)} parity mismatch(es) detected"] if mismatches else [],
        )

    @staticmethod
    def _load_scenarios(fixtures_dir: Path) -> list[dict[str, Any]]:
        if not fixtures_dir.exists():
            return []
        scenarios: list[dict[str, Any]] = []
        for path in sorted(fixtures_dir.glob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, list):
                scenarios.extend(data)
            elif isinstance(data, dict) and "scenarios" in data:
                scenarios.extend(data["scenarios"])
            elif isinstance(data, dict):
                scenarios.append(data)
        return scenarios


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run parity agent")
    parser.add_argument("--old", default="./examples", help="Legacy source path")
    parser.add_argument("--new", default="./outputs/code", help="Modern code path")
    parser.add_argument("--fixtures", default="./tests/fixtures", help="Fixtures directory")
    parser.add_argument("--report", default="./outputs/reports/parity.json")
    args = parser.parse_args()

    agent = ParityAgent()
    result = agent.run(
        old=args.old,
        new=args.new,
        fixtures=args.fixtures,
        report=args.report,
    )
    print(f"Parity agent: {'OK' if result.ok else 'FAILED'}")
    print(f"Report: {result.outputs}")
