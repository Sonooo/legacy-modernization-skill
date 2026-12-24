"""End-to-end and regression tests for the modernization pipeline."""

from __future__ import annotations

import json
from pathlib import Path

from agents.build_agent import BuildAgent
from agents.coverage_agent import CoverageAgent
from agents.design_agent import DesignAgent
from agents.inventory_agent import InventoryAgent
from agents.parity_agent import ParityAgent
from agents.rule_extraction_agent import RuleExtractionAgent
from core.db_extractor import extract_database_objects_from_text
from core.parser import CobolParser, JavaScriptParser


def test_db_extractor_parses_create_or_replace_procedure():
    sql = (
        "CREATE OR REPLACE PROCEDURE VALIDATE_ORDER (\n"
        "  p_order_amount IN NUMBER\n"
        ") IS\n"
        "BEGIN\n"
        "  IF p_order_amount > 10000 THEN\n"
        "    NULL;\n"
        "  END IF;\n"
        "END VALIDATE_ORDER;\n"
    )
    objs = extract_database_objects_from_text(sql, "VALIDATE_ORDER.sql")
    assert len(objs) == 1
    assert objs[0]["name"] == "VALIDATE_ORDER"
    assert objs[0]["type"] == "PROCEDURE"
    assert objs[0]["line_start"] == 1
    assert objs[0]["line_end"] == 8


def test_cobol_parser_extracts_objects_and_constants():
    cobol = (
        "       IDENTIFICATION DIVISION.\n"
        "       PROGRAM-ID. ORDER-VALIDATION.\n"
        "      * This is a comment with IF SHOULD-BE-IGNORED\n"
        "       DATA DIVISION.\n"
        "       WORKING-STORAGE SECTION.\n"
        "       01 WS-DISCOUNT-RATE PIC 9V99 VALUE 0.10.\n"
        "       PROCEDURE DIVISION.\n"
        "       MAIN-LOGIC.\n"
        "           IF WS-AMOUNT > 10000\n"
        "               COMPUTE WS-FINAL = WS-AMOUNT * 0.9\n"
        "           END-IF.\n"
    )
    parser = CobolParser()
    tree = parser.parse_text(cobol, "ORDER-VALIDATION.cbl")
    obj_names = [o["name"] for o in tree["objects"]]
    assert "ORDER-VALIDATION" in obj_names
    assert "MAIN-LOGIC" in obj_names

    rules = parser.extract_rules(tree)
    types = [r["type"] for r in rules]
    assert "constant" in types
    assert "decision" in types
    assert "calculation" in types
    assert any(r["raw_snippet"] == "WS-DISCOUNT-RATE = 0.10" for r in rules)
    # Comment line must not be extracted
    assert all("SHOULD-BE-IGNORED" not in r["raw_snippet"] for r in rules)


def test_inventory_deduplicates_overlapping_paths_and_ignores_init(tmp_path):
    legacy = tmp_path / "legacy"
    db = legacy / "db"
    db.mkdir(parents=True)
    (legacy / "__init__.py").write_text("", encoding="utf-8")
    (legacy / "SAMPLE.cbl").write_text("       PROGRAM-ID. SAMPLE.\n", encoding="utf-8")
    (db / "PROC.sql").write_text(
        "CREATE OR REPLACE PROCEDURE MY_PROC IS\nBEGIN\n  IF 1=1 THEN NULL; END IF;\nEND MY_PROC;\n",
        encoding="utf-8",
    )

    agent = InventoryAgent(config_path="project.config.json")
    agent.config["legacy"]["source_paths"] = [str(legacy)]
    agent.config["legacy"]["db_script_paths"] = [str(db)]
    agent.outputs_root = tmp_path / "outputs"

    result = agent.run()
    assert result.ok is True
    paths = [a["path"] for a in result.records]
    assert len(paths) == 2
    assert all("__init__.py" not in p for p in paths)
    sql_artefact = next(a for a in result.records if a["path"].endswith("PROC.sql"))
    assert sql_artefact["type"] == "db_script"
    assert sql_artefact["objects"][0]["provenance"]["source_path"] == sql_artefact["path"]
    assert sql_artefact["objects"][0]["object_type"] == "PROCEDURE"


def test_rule_extraction_db_line_numbers_and_deterministic_ids(tmp_path):
    sql_path = tmp_path / "VALIDATE_ORDER.sql"
    sql_path.write_text(
        "CREATE OR REPLACE PROCEDURE VALIDATE_ORDER IS\n"
        "BEGIN\n"
        "  IF p_order_amount > 10000 THEN\n"
        "    NULL;\n"
        "  END IF;\n"
        "END VALIDATE_ORDER;\n",
        encoding="utf-8",
    )
    artefact = {"path": str(sql_path), "type": "db_script", "encoding": "utf-8"}

    agent = RuleExtractionAgent(config_path="project.config.json")
    res1 = agent._extract_rules_from_text(sql_path.read_text(encoding="utf-8"), artefact)
    res2 = agent._extract_rules_from_text(sql_path.read_text(encoding="utf-8"), artefact)

    ids1 = [r["id"] for r in res1["rules"]]
    ids2 = [r["id"] for r in res2["rules"]]
    assert ids1 == ids2, "Rule IDs must be deterministic across runs"

    db_decisions = [r for r in res1["rules"] if r["type"] == "db_decision"]
    assert len(db_decisions) == 1
    assert db_decisions[0]["provenance"]["line_start"] == 3


def test_design_build_coverage_and_parity_flow(tmp_path):
    # Minimal inventory -> rules -> design -> build -> coverage -> parity
    out_dir = tmp_path / "outputs"
    rules_dir = out_dir / "rules"
    rules_dir.mkdir(parents=True)
    rules_path = rules_dir / "rules.json"
    rules_path.write_text(
        json.dumps(
            {
                "generated_at": "2026-01-01",
                "total_rules": 1,
                "rules": [
                    {
                        "id": "RULE-abc12345",
                        "type": "decision",
                        "description": "Order threshold",
                        "raw_snippet": "IF WS-ORDER-AMOUNT > 10000",
                        "provenance": {"source_path": "ORDER-VALIDATION.cbl", "line_start": 16},
                        "coverage_status": "migrated",
                        "modern_equivalent": None,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    questions_path = rules_dir / "business_questions.json"
    questions_path.write_text(
        json.dumps({"generated_at": "2026-01-01", "total_questions": 0, "questions": []}),
        encoding="utf-8",
    )

    # Design accepts string stack override without crashing
    design_agent = DesignAgent(config_path="project.config.json")
    design_agent.outputs_root = out_dir
    d_res = design_agent.run(rules=str(rules_path), stack="FastAPI", module="order-validation")
    assert d_res.ok is True
    assert "FastAPI" in d_res.records[0]["modern_layer"]

    # Build creates rule file + barrel index.ts
    build_agent = BuildAgent(config_path="project.config.json")
    build_agent.outputs_root = out_dir
    b_res = build_agent.run(design=d_res.outputs[0], ai_tool="claude_code")
    assert b_res.ok is True
    assert any(p.endswith("index.ts") for p in b_res.outputs)

    # Coverage detects missing parity test for migrated rule
    cov_agent = CoverageAgent(config_path="project.config.json")
    cov_agent.outputs_root = out_dir
    c_fail = cov_agent.run(
        rules=str(rules_path),
        questions=str(questions_path),
        design=d_res.outputs[0],
        module="order-validation",
        tests_dir=str(tmp_path / "empty_tests"),
    )
    assert c_fail.ok is False
    checks = {c["id"]: c for c in c_fail.metadata["report"]["checks"]}
    assert checks["COV-004"]["passed"] is False
    assert checks["COV-005"]["passed"] is True

    # Adding a test file referencing the rule ID passes COV-004
    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "test_orders.py").write_text("# covers RULE-abc12345\n", encoding="utf-8")
    c_pass = cov_agent.run(
        rules=str(rules_path),
        questions=str(questions_path),
        design=d_res.outputs[0],
        module="order-validation",
        tests_dir=str(tests_dir),
    )
    assert c_pass.ok is True

    # Parity detects mismatch and passes on matching baseline
    fixtures = tmp_path / "fixtures"
    fixtures.mkdir()
    (fixtures / "pass.json").write_text(
        json.dumps([{"id": "S1", "expected_output": 1, "actual_output": 1}]),
        encoding="utf-8",
    )
    parity_agent = ParityAgent(config_path="project.config.json")
    p_res = parity_agent.run(
        old="old", new="new", fixtures=str(fixtures), report=str(out_dir / "parity.json")
    )
    assert p_res.ok is True
    assert p_res.records[0]["status"] == "passed"

    (fixtures / "fail.json").write_text(
        json.dumps([{"id": "S2", "expected_output": 1, "actual_output": 2}]),
        encoding="utf-8",
    )
    p_fail = parity_agent.run(
        old="old", new="new", fixtures=str(fixtures), report=str(out_dir / "parity_fail.json")
    )
    assert p_fail.ok is False
    assert p_fail.records[0]["status"] == "failed"


def test_javascript_parser_multiline_routes_and_react_components(tmp_path):
    route_src = (
        "const express = require('express');\n"
        "const router = express.Router();\n"
        "router.get(\n"
        '  "order/all/:userId",\n'
        "  isSignedIn,\n"
        "  getAllOrders\n"
        ");\n"
    )
    parser = JavaScriptParser()
    route_tree = parser.parse_text(route_src, "routes/order.js")
    assert any(o["type"] == "route" and o["name"] == "GET order/all/:userId" for o in route_tree["objects"])
    route_rules = parser.extract_rules(route_tree)
    assert any(r["provenance"]["object_name"] == "GET order/all/:userId" and r["provenance"]["line_start"] == 3 for r in route_rules)

    comp_src = (
        "import React from 'react';\n"
        "const OrdersPage = () => {\n"
        "  return <div>Orders</div>;\n"
        "};\n"
        "export default OrdersPage;\n"
    )
    comp_tree = parser.parse_text(comp_src, "src/admin/Orders.js")
    assert any(o["type"] == "component" and o["name"] == "OrdersPage" and o["line_start"] == 2 for o in comp_tree["objects"])

    # Doc files must not generate false-positive legacy_intent questions
    readme = tmp_path / "README.md"
    readme.write_text("productId : xxx,\n", encoding="utf-8")
    agent = RuleExtractionAgent(config_path="project.config.json")
    extracted = agent._extract_rules_from_text(
        readme.read_text(encoding="utf-8"),
        {"path": str(readme), "type": "code", "encoding": "utf-8"},
    )
    assert extracted["rules"] == []
    assert extracted["questions"] == []


def test_six_stage_hitl_lifecycle_gates_build_until_approved(tmp_path):
    from agents.approval_agent import ApprovalAgent
    from agents.documentation_agent import DocumentationAgent
    from agents.planning_agent import PlanningAgent

    out_dir = tmp_path / "outputs"
    (out_dir / "inventory").mkdir(parents=True)
    (out_dir / "rules").mkdir(parents=True)
    (out_dir / "designs").mkdir(parents=True)

    (out_dir / "inventory" / "inventory.json").write_text(
        json.dumps({"legacy_language": "MERN", "database": "MongoDB", "artefacts": [{"path": "routes/order.js", "type": "code", "objects": [{"name": "GET /orders", "type": "route", "line_start": 1}]}]}),
        encoding="utf-8",
    )
    (out_dir / "rules" / "rules.json").write_text(
        json.dumps({"rules": [{"id": "RULE-1", "type": "process", "raw_snippet": "router.get('/orders')", "provenance": {"source_path": "routes/order.js", "line_start": 1}}]}),
        encoding="utf-8",
    )
    (out_dir / "designs" / "design_all.json").write_text(
        json.dumps({"rule_mappings": [{"rule_id": "RULE-1", "rule_type": "process", "modern_layer": "NestJS", "modern_equivalent": "OrdersController", "status": "mapped"}]}),
        encoding="utf-8",
    )

    cfg = "project.config.json"
    doc_agent = DocumentationAgent(config_path=cfg)
    doc_agent.outputs_root = out_dir
    d_res = doc_agent.run()
    assert d_res.ok is True
    assert (out_dir / "docs" / "LEGACY_ARCHITECTURE.md").exists()
    assert (out_dir / "docs" / "LEGACY_FUNCTIONALITIES.md").exists()

    plan_agent = PlanningAgent(config_path=cfg)
    plan_agent.outputs_root = out_dir
    p_res = plan_agent.run()
    assert p_res.ok is True
    assert (out_dir / "plan" / "MODERNIZATION_PLAN.md").exists()
    assert (out_dir / "plan" / "client_approval.json").exists()

    approval_agent = ApprovalAgent(config_path=cfg)
    approval_agent.outputs_root = out_dir
    blocked = approval_agent.run()
    assert blocked.ok is False

    approved = approval_agent.run(approve=True, by="Client", notes="Looks good")
    assert approved.ok is True
    assert approved.records[0]["status"] == "approved"
