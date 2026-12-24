"""Tests for the coverage gate logic."""

from __future__ import annotations

import json
from pathlib import Path

from agents.coverage_agent import CoverageAgent


def test_gate_fails_when_rule_missing_provenance(tmp_path):
    rules_path = tmp_path / "rules.json"
    rules_path.write_text(
        json.dumps(
            {
                "generated_at": "2026-01-01",
                "total_rules": 1,
                "rules": [
                    {
                        "id": "RULE-0001",
                        "type": "calculation",
                        "description": "No provenance",
                        "provenance": {},
                        "coverage_status": "covered",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    agent = CoverageAgent(config_path="project.config.json")
    result = agent.run(rules=str(rules_path), module="test", fail_on_gap=False)

    assert result.ok is False
    report = result.metadata["report"]
    assert report["decision"] == "BLOCK"
    assert any(c["id"] == "COV-001" and not c["passed"] for c in report["checks"])


def test_gate_passes_when_all_rules_have_provenance_and_coverage(tmp_path):
    rules_path = tmp_path / "rules.json"
    rules_path.write_text(
        json.dumps(
            {
                "generated_at": "2026-01-01",
                "total_rules": 1,
                "rules": [
                    {
                        "id": "RULE-0001",
                        "type": "calculation",
                        "description": "Has provenance",
                        "provenance": {"source_path": "ORDER-VALIDATION.cbl", "line_start": 10},
                        "coverage_status": "covered",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / "business_questions.json").write_text(
        json.dumps({"generated_at": "2026-01-01", "total_questions": 0, "questions": []}),
        encoding="utf-8",
    )

    agent = CoverageAgent(config_path="project.config.json")
    result = agent.run(
        rules=str(rules_path),
        questions=str(tmp_path / "business_questions.json"),
        module="test",
        fail_on_gap=True,
    )

    assert result.ok is True
    report = result.metadata["report"]
    assert report["decision"] == "RELEASE"
