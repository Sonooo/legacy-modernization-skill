"""Bootstrap a legacy modernization project.

Creates folder structure, example config, and a sample legacy artefact so the
agent pipeline can be exercised immediately.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def bootstrap(project_name: str = "legacy-modernization-agent") -> None:
    project_root = ROOT / project_name
    folders = [
        "agents",
        "core",
        "core/prompts",
        "tools",
        "scripts",
        "tests",
        "docs",
        "examples/sample_legacy",
        "outputs/inventory",
        "outputs/rules",
        "outputs/designs",
        "outputs/code",
        "outputs/reports",
    ]
    for folder in folders:
        (project_root / folder).mkdir(parents=True, exist_ok=True)
        (project_root / folder / "__init__.py").touch()

    # Example config
    config_example = {
        "project": {"name": project_name, "version": "1.0.0"},
        "legacy": {
            "language": "COBOL",
            "database": "Oracle",
            "source_paths": ["./examples/sample_legacy"],
            "db_script_paths": ["./examples/sample_legacy/db"],
        },
        "target": {
            "frontend": "Next.js 14",
            "backend": "NestJS",
            "database": "PostgreSQL 15",
        },
        "coverage": {
            "require_source_citation": True,
            "require_branch_accounting": True,
            "require_business_signoff": True,
            "require_parity_tests": True,
            "fail_on_open_questions": True,
        },
    }
    (project_root / "project.config.json.example").write_text(
        json.dumps(config_example, indent=2), encoding="utf-8"
    )

    # Sample legacy COBOL program
    sample_cobol = """       IDENTIFICATION DIVISION.
       PROGRAM-ID. ORDER-VALIDATION.
       ENVIRONMENT DIVISION.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-ORDER-AMOUNT   PIC 9(7)V99.
       01 WS-DISCOUNT-RATE  PIC 9V99 VALUE 0.10.
       01 WS-FINAL-AMOUNT   PIC 9(7)V99.
       01 WS-ELIGIBLE       PIC X VALUE 'N'.

       PROCEDURE DIVISION.
       MAIN-LOGIC.
           DISPLAY 'Enter order amount: '.
           ACCEPT WS-ORDER-AMOUNT.

           IF WS-ORDER-AMOUNT GREATER THAN 10000
               MOVE 'Y' TO WS-ELIGIBLE
               COMPUTE WS-FINAL-AMOUNT = WS-ORDER-AMOUNT * (1 - WS-DISCOUNT-RATE)
           ELSE
               MOVE 'N' TO WS-ELIGIBLE
               COMPUTE WS-FINAL-AMOUNT = WS-ORDER-AMOUNT
           END-IF.

           DISPLAY 'Final amount: ' WS-FINAL-AMOUNT.
           DISPLAY 'Eligible: ' WS-ELIGIBLE.
           STOP RUN.
"""
    (project_root / "examples" / "sample_legacy" / "ORDER-VALIDATION.cbl").write_text(
        sample_cobol, encoding="utf-8"
    )

    # Sample stored procedure
    sample_sql = """CREATE OR REPLACE PROCEDURE VALIDATE_ORDER (
  p_order_amount IN NUMBER,
  p_final_amount OUT NUMBER,
  p_eligible OUT VARCHAR2
) IS
  v_discount_rate NUMBER := 0.10;
BEGIN
  IF p_order_amount > 10000 THEN
    p_eligible := 'Y';
    p_final_amount := p_order_amount * (1 - v_discount_rate);
  ELSE
    p_eligible := 'N';
    p_final_amount := p_order_amount;
  END IF;
END VALIDATE_ORDER;
"""
    (project_root / "examples" / "sample_legacy" / "db" / "VALIDATE_ORDER.sql").parent.mkdir(
        parents=True, exist_ok=True
    )
    (project_root / "examples" / "sample_legacy" / "db" / "VALIDATE_ORDER.sql").write_text(
        sample_sql, encoding="utf-8"
    )

    print(f"Project bootstrapped at {project_root}")
    print("Next steps:")
    print(f"  1. cp {project_root}/project.config.json.example {project_root}/project.config.json")
    print(f"  2. python -m agents.inventory_agent --input ./examples/sample_legacy --output ./outputs/inventory")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Bootstrap legacy modernization agent project")
    parser.add_argument("--name", default="legacy-modernization-agent", help="Project name")
    args = parser.parse_args()
    bootstrap(args.name)
