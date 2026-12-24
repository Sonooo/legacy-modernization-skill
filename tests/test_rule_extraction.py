"""Tests for rule extraction from sample legacy COBOL."""

from __future__ import annotations

import json
from pathlib import Path

from agents.rule_extraction_agent import RuleExtractionAgent


def test_extraction_creates_rules_with_provenance(tmp_path):
    # Write a tiny COBOL file
    cobol = tmp_path / "SAMPLE.cbl"
    cobol.write_text(
        "       IF WS-AMOUNT GREATER THAN 1000\n"
        "           COMPUTE WS-FINAL = WS-AMOUNT * 0.9\n"
        "       ELSE\n"
        "           COMPUTE WS-FINAL = WS-AMOUNT\n"
        "       END-IF.\n",
        encoding="utf-8",
    )

    artefact = {
        "path": str(cobol),
        "type": "code",
        "encoding": "utf-8",
    }

    agent = RuleExtractionAgent(config_path="project.config.json")
    extracted = agent._extract_rules_from_text(cobol.read_text(encoding="utf-8"), artefact)

    rules = extracted["rules"]
    assert len(rules) >= 2, f"Expected at least 2 rules, got {len(rules)}"
    for rule in rules:
        assert rule["provenance"]["source_path"] == str(cobol)
        assert rule["provenance"]["line_start"] is not None
        assert rule["id"].startswith("RULE-")
