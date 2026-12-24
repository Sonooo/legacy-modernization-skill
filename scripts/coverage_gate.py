"""CLI coverage gate.

Usage:
    python scripts/coverage_gate.py --rules ./outputs/rules/rules.json --module orders --fail-on-gap
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents.coverage_agent import CoverageAgent  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Run coverage gate")
    parser.add_argument("--rules", default="./outputs/rules/rules.json", help="Path to rules.json")
    parser.add_argument("--questions", default="./outputs/rules/business_questions.json")
    parser.add_argument("--module", default=None, help="Module name for report")
    parser.add_argument("--fail-on-gap", action="store_true", help="Exit non-zero if gate fails")
    parser.add_argument("--config", default="project.config.json")
    args = parser.parse_args()

    agent = CoverageAgent(config_path=args.config)
    result = agent.run(
        rules=args.rules,
        questions=args.questions,
        module=args.module,
        fail_on_gap=args.fail_on_gap,
    )

    print(f"Agent: {result.agent}")
    print(f"OK: {result.ok}")
    print(f"Errors: {result.errors}")
    if result.metadata and "report" in result.metadata:
        report = result.metadata["report"]
        print(f"Decision: {report['decision']}")
        for c in report["checks"]:
            print(f"  [{'PASS' if c['passed'] else 'FAIL'}] {c['id']} - {c['name']}")

    if args.fail_on_gap:
        return 0 if result.ok else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
