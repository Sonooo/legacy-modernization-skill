"""CLI parity test runner.

Executes ParityAgent against shared fixture scenarios and writes a parity report.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents.parity_agent import ParityAgent  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Run old vs new parity tests")
    parser.add_argument("--old", required=True, help="Legacy system path or entrypoint")
    parser.add_argument("--new", required=True, help="Modern system path or entrypoint")
    parser.add_argument("--fixtures", default="./tests/fixtures", help="Shared test fixtures")
    parser.add_argument("--report", default="./outputs/reports/parity.json")
    parser.add_argument("--config", default="project.config.json")
    args = parser.parse_args()

    agent = ParityAgent(config_path=args.config)
    result = agent.run(
        old=args.old,
        new=args.new,
        fixtures=args.fixtures,
        report=args.report,
    )

    report = result.records[0] if result.records else {}
    print(json.dumps(report, indent=2))
    return 0 if result.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
