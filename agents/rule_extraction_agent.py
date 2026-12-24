"""Rule extraction agent.

Reads the inventory and legacy source, extracts business rules, and records
provenance so every rule can be traced back to code or a stored procedure.
Surfaces clarification questions where legacy intent is ambiguous.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from core.db_extractor import extract_database_objects_from_text
from core.parser import deterministic_rule_id, get_parser

from .base import AgentResult, BaseAgent, Provenance


class RuleExtractionAgent(BaseAgent):
    """Extract business rules from legacy code and database procedures."""

    def run(self, **kwargs) -> AgentResult:
        inventory_path = Path(kwargs.get("inventory", self.outputs_root / "inventory" / "inventory.json"))
        if not inventory_path.exists():
            raise FileNotFoundError(f"Inventory not found: {inventory_path}")

        inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
        artefacts = inventory.get("artefacts", [])

        rules: list[dict[str, Any]] = []
        questions: list[dict[str, Any]] = []

        for artefact in artefacts:
            path = Path(artefact["path"])
            if not path.exists():
                continue
            text = path.read_text(encoding=artefact.get("encoding", "utf-8"), errors="replace")

            extracted = self._extract_rules_from_text(text, artefact)
            rules.extend(extracted["rules"])
            questions.extend(extracted["questions"])

        # Deduplicate by deterministic rule id
        seen: set[str] = set()
        unique_rules: list[dict[str, Any]] = []
        for rule in rules:
            rid = rule["id"]
            if rid not in seen:
                seen.add(rid)
                unique_rules.append(rule)

        output_dir = Path(kwargs["output"]) if kwargs.get("output") else self.outputs_root / "rules"
        output_dir.mkdir(parents=True, exist_ok=True)

        rules_payload = {
            "generated_at": self._now_iso(),
            "source_inventory": inventory_path.as_posix(),
            "total_rules": len(unique_rules),
            "rules": unique_rules,
        }
        self._write_json(output_dir / "rules.json", rules_payload)

        questions_payload = {
            "generated_at": self._now_iso(),
            "total_questions": len(questions),
            "questions": questions,
        }
        self._write_json(output_dir / "business_questions.json", questions_payload)

        # Human readable question list
        lines = [f"# Business Clarification Questions ({self._now_iso()})", ""]
        if not questions:
            lines.append("No open questions detected.")
        else:
            for q in questions:
                lines.append(f"## {q['id']} - {q['topic']}")
                lines.append(f"- Question: {q['question']}")
                lines.append(f"- Context: {q['context']}")
                lines.append(f"- Related rule(s): {', '.join(q.get('related_rules', []))}")
                lines.append(f"- Suggested answer type: {q.get('answer_type', 'text')}")
                lines.append("")
        (output_dir / "business_questions.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

        return AgentResult(
            ok=True,
            agent="rule_extraction_agent",
            inputs=[inventory_path.as_posix()],
            outputs=[
                (output_dir / "rules.json").as_posix(),
                (output_dir / "business_questions.json").as_posix(),
            ],
            records=unique_rules,
            questions=questions,
        )

    def _extract_rules_from_text(
        self, text: str, artefact: dict[str, Any]
    ) -> dict[str, list[dict[str, Any]]]:
        rules: list[dict[str, Any]] = []
        questions: list[dict[str, Any]] = []
        path = artefact["path"]
        source_type = artefact["type"]
        lines = text.splitlines()

        if source_type == "db_script":
            return self._extract_db_script_rules(text, lines, artefact)

        # --- Code rule extraction (use registered parser when available) ---
        language = self.config.get("legacy", {}).get("language")
        parser = get_parser(language)
        if hasattr(parser, "parse_text"):
            tree = parser.parse_text(text, path)
            parsed_rules = parser.extract_rules(tree)
            for pr in parsed_rules:
                prov = pr["provenance"]
                rules.append(
                    self._make_rule(
                        rule_type=pr["type"],
                        description=pr["description"],
                        source=path,
                        line=prov["line_start"],
                        artefact=artefact,
                        raw=pr["raw_snippet"],
                        object_name=prov.get("object_name"),
                        object_type=prov.get("object_type"),
                    )
                )
        else:
            rules.extend(self._extract_generic_code_rules(lines, artefact))

        # Unclear legacy intent markers (skip documentation/asset files)
        _doc_suffixes = {".md", ".txt", ".rst", ".json", ".html", ".css"}
        if Path(path).suffix.lower() not in _doc_suffixes:
            for idx, line in enumerate(lines, start=1):
                upper = line.upper().strip()
                if re.search(r"\b(?:TODO|FIXME|HACK|XXX|TEMP|REVIEW)\b", upper):
                    related = [
                        r["id"]
                        for r in rules
                        if r.get("provenance", {}).get("line_start") == idx
                    ][-3:]
                    questions.append(
                        self._make_question(
                            topic="legacy_intent",
                            question=f"What is the intended business behaviour of line {idx} in {path}?",
                            context=line.strip(),
                            related_rules=related,
                            artefact=artefact,
                            line=idx,
                        )
                    )

        return {"rules": rules, "questions": questions}

    def _extract_generic_code_rules(
        self, lines: list[str], artefact: dict[str, Any]
    ) -> list[dict[str, Any]]:
        rules: list[dict[str, Any]] = []
        path = artefact["path"]

        for idx, line in enumerate(lines, start=1):
            stripped = line.strip()
            upper = stripped.upper()
            if not upper:
                continue

            if re.match(r"^(MOVE|COMPUTE|ADD|SUBTRACT|MULTIPLY|DIVIDE)\b", upper):
                rules.append(
                    self._make_rule(
                        rule_type="calculation",
                        description=f"Legacy arithmetic/move at {path}:{idx}",
                        source=path,
                        line=idx,
                        artefact=artefact,
                        raw=stripped,
                    )
                )
            elif re.match(r"^(IF|EVALUATE|WHEN)\b", upper):
                rules.append(
                    self._make_rule(
                        rule_type="decision",
                        description=f"Legacy conditional logic at {path}:{idx}",
                        source=path,
                        line=idx,
                        artefact=artefact,
                        raw=stripped,
                    )
                )
            elif re.match(r"^(PERFORM|CALL)\b", upper):
                rules.append(
                    self._make_rule(
                        rule_type="process",
                        description=f"Legacy program/paragraph invocation at {path}:{idx}",
                        source=path,
                        line=idx,
                        artefact=artefact,
                        raw=stripped,
                    )
                )
            elif re.search(r"\b(EXEC\s+SQL|OPEN|FETCH|CLOSE|INSERT|UPDATE|DELETE|SELECT)\b", upper):
                rules.append(
                    self._make_rule(
                        rule_type="data_access",
                        description=f"Legacy data access at {path}:{idx}",
                        source=path,
                        line=idx,
                        artefact=artefact,
                        raw=stripped,
                    )
                )
        return rules

    def _extract_db_script_rules(
        self, text: str, lines: list[str], artefact: dict[str, Any]
    ) -> dict[str, list[dict[str, Any]]]:
        rules: list[dict[str, Any]] = []
        questions: list[dict[str, Any]] = []
        path = artefact["path"]
        db_objects = extract_database_objects_from_text(text, path)

        for obj in db_objects:
            obj_name = obj["name"]
            obj_type = obj["type"]
            start_line = obj["line_start"]
            end_line = obj["line_end"]

            rules.append(
                self._make_rule(
                    rule_type="stored_procedure",
                    description=f"Database {obj_type.lower()} {obj_name} at {path}:{start_line}",
                    source=path,
                    line=start_line,
                    line_end=end_line,
                    artefact=artefact,
                    raw=f"{obj_name} definition",
                    object_name=obj_name,
                    object_type=obj_type,
                )
            )

            # Fix off-by-one: lines[start_line:] begins at 1-based line (start_line + 1)
            for line_no in range(start_line + 1, min(end_line, len(lines)) + 1):
                body_line = lines[line_no - 1]
                stripped = body_line.strip()
                if not stripped or stripped.startswith("--"):
                    continue
                bupper = stripped.upper()

                if re.match(r"^(IF|ELSIF|CASE|WHEN)\b", bupper):
                    rules.append(
                        self._make_rule(
                            rule_type="db_decision",
                            description=f"DB conditional logic in {obj_name} at {path}:{line_no}",
                            source=path,
                            line=line_no,
                            artefact=artefact,
                            raw=stripped,
                            object_name=obj_name,
                            object_type=obj_type,
                        )
                    )
                elif re.search(r"\b(INSERT|UPDATE|DELETE|SELECT|MERGE)\b", bupper):
                    rules.append(
                        self._make_rule(
                            rule_type="data_access",
                            description=f"DB data access in {obj_name} at {path}:{line_no}",
                            source=path,
                            line=line_no,
                            artefact=artefact,
                            raw=stripped,
                            object_name=obj_name,
                            object_type=obj_type,
                        )
                    )

                if re.search(r"\b(?:TODO|FIXME|HACK|XXX|TEMP|REVIEW)\b", bupper):
                    questions.append(
                        self._make_question(
                            topic="legacy_intent",
                            question=f"What is the intended business behaviour of line {line_no} in {path}?",
                            context=stripped,
                            related_rules=[],
                            artefact=artefact,
                            line=line_no,
                        )
                    )

        return {"rules": rules, "questions": questions}

    def _make_rule(
        self,
        rule_type: str,
        description: str,
        source: str | Path,
        line: int,
        artefact: dict[str, Any],
        raw: str = "",
        object_name: str | None = None,
        object_type: str | None = None,
        line_end: int | None = None,
    ) -> dict[str, Any]:
        source_str = str(source)
        prov = Provenance(
            source_type=artefact["type"],
            source_path=source_str,
            line_start=line,
            line_end=line_end if line_end is not None else line,
            object_name=object_name,
            object_type=object_type,
        )
        return {
            "id": deterministic_rule_id(source_str, line, rule_type, raw),
            "type": rule_type,
            "description": description,
            "raw_snippet": raw,
            "provenance": prov.__dict__,
            "status": "extracted",
            "modern_equivalent": None,
            "coverage_status": "pending",
            "extracted_at": self._now_iso(),
        }

    def _make_question(
        self,
        topic: str,
        question: str,
        context: str,
        related_rules: list[str],
        artefact: dict[str, Any],
        answer_type: str = "text",
        line: int | None = None,
    ) -> dict[str, Any]:
        qid_seed = f"{artefact['path']}:{line or 0}:{topic}:{context}"
        qid = f"Q-{deterministic_rule_id(qid_seed, 0, topic, '').split('-')[1]}"
        return {
            "id": qid,
            "topic": topic,
            "question": question,
            "context": context,
            "related_rules": related_rules,
            "answer_type": answer_type,
            "status": "open",
            "answered_by": None,
            "answered_at": None,
            "created_at": self._now_iso(),
            "source_path": artefact["path"],
        }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run rule extraction agent")
    parser.add_argument("--inventory", default=None, help="Path to inventory.json")
    parser.add_argument("--output", default=None, help="Output directory")
    args = parser.parse_args()

    agent = RuleExtractionAgent()
    kwargs: dict[str, Any] = {}
    if args.inventory:
        kwargs["inventory"] = args.inventory
    if args.output:
        kwargs["output"] = args.output
    result = agent.run(**kwargs)
    print(f"Rule extraction agent: {'OK' if result.ok else 'FAILED'}")
    print(f"Rules: {len(result.records)}")
    print(f"Questions: {len(result.questions)}")
    print(f"Outputs: {result.outputs}")
