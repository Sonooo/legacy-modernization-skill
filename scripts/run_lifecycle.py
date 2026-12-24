"""End-to-end 6-stage HITL modernization lifecycle runner.

Lifecycle stages:
  1. Parsing & extracting logic from legacy (InventoryAgent + RuleExtractionAgent)
  2. Documentation of architecture & functionalities (DocumentationAgent)
  3. Planning modernized app architecture (DesignAgent)
  4. Create plan document: architecture, design, epics, stories (PlanningAgent)
  5. Confirmation from client — Human-in-the-Middle gate (ApprovalAgent)
  6. Proceed with development of modernized application (BuildAgent + CoverageAgent + ParityAgent)

Usage:
    python scripts/run_lifecycle.py --config project.config.mern.json
    python scripts/run_lifecycle.py --config project.config.mern.json --approve --by "Saurabh"
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agents.approval_agent import ApprovalAgent  # noqa: E402
from agents.build_agent import BuildAgent  # noqa: E402
from agents.coverage_agent import CoverageAgent  # noqa: E402
from agents.design_agent import DesignAgent  # noqa: E402
from agents.documentation_agent import DocumentationAgent  # noqa: E402
from agents.inventory_agent import InventoryAgent  # noqa: E402
from agents.parity_agent import ParityAgent  # noqa: E402
from agents.planning_agent import PlanningAgent  # noqa: E402
from agents.rule_extraction_agent import RuleExtractionAgent  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Run 6-stage HITL modernization lifecycle")
    parser.add_argument("--config", default="project.config.json")
    parser.add_argument("--ai-tool", default="antigravity")
    parser.add_argument("--approve", action="store_true", help="Record client approval at Stage 5")
    parser.add_argument("--by", default=None, help="Client approver name")
    parser.add_argument("--notes", default=None, help="Client approval notes")
    args = parser.parse_args()

    cfg = args.config

    print("[Stage 1/6] Parsing & extracting logic from legacy...")
    inv = InventoryAgent(config_path=cfg).run()
    rules = RuleExtractionAgent(config_path=cfg).run()
    print(f"  Artefacts: {len(inv.records)} | Rules: {len(rules.records)} | Questions: {len(rules.questions)}")

    print("[Stage 2/6] Generating legacy architecture & functionality documentation...")
    docs = DocumentationAgent(config_path=cfg).run()
    print(f"  Documents: {docs.outputs}")

    print("[Stage 3/6] Planning modernized architecture mappings...")
    design = DesignAgent(config_path=cfg).run()
    print(f"  Design mappings: {len(design.records)}")

    print("[Stage 4/6] Creating plan document (architecture, design, epics, stories)...")
    plan = PlanningAgent(config_path=cfg).run()
    print(f"  Epics: {len(plan.records)} | Outputs: {plan.outputs}")

    print("[Stage 5/6] Client Human-in-the-Middle (HITL) approval gate...")
    approval = ApprovalAgent(config_path=cfg).run(
        approve=args.approve,
        by=args.by,
        notes=args.notes,
    )
    if not approval.ok:
        print(f"  PAUSED: {approval.errors[0]}")
        return 2

    print(f"  APPROVED by {approval.records[0]['approved_by']} at {approval.records[0]['approved_at']}")

    print("[Stage 6/6] Proceeding with modernized application development...")
    build = BuildAgent(config_path=cfg).run(ai_tool=args.ai_tool, require_approval=True)
    cov = CoverageAgent(config_path=cfg).run()
    parity = ParityAgent(config_path=cfg).run()
    print(f"  Build files: {len(build.outputs)}")
    print(f"  Coverage gate: {cov.metadata['report']['decision']}")
    print(f"  Parity status: {parity.records[0]['status']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
