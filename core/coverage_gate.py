"""Reusable no-logic-left-behind coverage gate helpers."""

from __future__ import annotations

from typing import Any


def evaluate_coverage_gate(
    rules: list[dict[str, Any]],
    questions: list[dict[str, Any]],
    design_data: dict[str, Any] | None = None,
    *,
    require_citation: bool = True,
    require_signoff: bool = True,
    require_branch: bool = True,
) -> dict[str, Any]:
    """Evaluate core coverage checks and return a summary dict."""
    missing_provenance = [
        r["id"] for r in rules if not r.get("provenance", {}).get("source_path")
    ]
    not_covered = [
        r["id"]
        for r in rules
        if r.get("coverage_status") not in ("covered", "migrated", "deprecated")
    ]
    open_questions = [q["id"] for q in questions if q.get("status") == "open"]

    mapped_ids: set[str] = set()
    if design_data:
        for mapping in design_data.get("rule_mappings", []):
            if mapping.get("modern_equivalent"):
                mapped_ids.add(mapping["rule_id"])

    branch_gaps = [
        r["id"]
        for r in rules
        if r.get("type") in ("decision", "db_decision")
        and r.get("coverage_status") != "deprecated"
        and not r.get("modern_equivalent")
        and r["id"] not in mapped_ids
    ]

    checks = [
        {"id": "COV-001", "passed": (not require_citation) or not missing_provenance, "details": missing_provenance},
        {"id": "COV-002", "passed": not not_covered, "details": not_covered},
        {"id": "COV-003", "passed": (not require_signoff) or not open_questions, "details": open_questions},
        {"id": "COV-005", "passed": (not require_branch) or not branch_gaps, "details": branch_gaps},
    ]
    passed = all(c["passed"] for c in checks)
    return {
        "gate_passed": passed,
        "decision": "RELEASE" if passed else "BLOCK",
        "checks": checks,
    }
