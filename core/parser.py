"""Pluggable legacy language parsers.

Implement a real parser per legacy language (COBOL, PL/I, C#, Java, VB6, ...)
and register it here. The inventory and rule agents call the parser for the
configured language instead of the coarse regex heuristics.
"""

from __future__ import annotations

import hashlib
import re
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any


def deterministic_rule_id(
    source_path: str, line: int, rule_type: str, raw: str
) -> str:
    """Generate a stable rule ID derived from provenance and snippet."""
    payload = f"{source_path}:{line}:{rule_type}:{raw.strip()}"
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:8]
    return f"RULE-{digest}"


class LegacyParser(ABC):
    @abstractmethod
    def parse_file(self, path: Path) -> dict[str, Any]:
        """Return structured representation: objects, paragraphs, calls, data access."""
        raise NotImplementedError

    @abstractmethod
    def extract_rules(self, tree: dict[str, Any]) -> list[dict[str, Any]]:
        """Extract business rules with provenance from a parsed file."""
        raise NotImplementedError


class StubParser(LegacyParser):
    """Temporary parser that returns the raw text. Replace with a real parser."""

    def parse_file(self, path: Path) -> dict[str, Any]:
        return {
            "path": str(path),
            "raw_text": path.read_text(encoding="utf-8", errors="replace"),
            "objects": [],
        }

    def extract_rules(self, tree: dict[str, Any]) -> list[dict[str, Any]]:
        return []


class CobolParser(LegacyParser):
    """Structured heuristic parser for COBOL programs.

    Extracts PROGRAM-ID, divisions/sections, paragraphs, WORKING-STORAGE
    constants (including hyphenated names), and business-logic statements
    while skipping comment lines.
    """

    _PROGRAM_ID_RE = re.compile(r"\bPROGRAM-ID\.\s+([A-Z0-9-]+)", re.IGNORECASE)
    _PARAGRAPH_RE = re.compile(r"^([A-Z0-9][A-Z0-9-]*)\.\s*$", re.IGNORECASE)
    _CONSTANT_RE = re.compile(
        r"^\s*(?:01|05|10|77|88)\s+([A-Z0-9-]+)\s+.*?\bVALUE\s+(?:IS\s+)?(.+?)\.\s*$",
        re.IGNORECASE,
    )
    _SKIP_PARAGRAPHS = {
        "IDENTIFICATION",
        "ENVIRONMENT",
        "DATA",
        "PROCEDURE",
        "WORKING-STORAGE",
        "LINKAGE",
        "FILE",
        "CONFIGURATION",
        "INPUT-OUTPUT",
        "END-IF",
        "STOP RUN",
    }

    @staticmethod
    def _is_comment(line: str) -> bool:
        stripped = line.lstrip()
        if not stripped:
            return True
        # Fixed-format COBOL comment indicator in column 7
        if len(line) >= 7 and line[6] in ("*", "/"):
            return True
        return stripped.startswith("*>")

    def parse_file(self, path: Path) -> dict[str, Any]:
        text = path.read_text(encoding="utf-8", errors="replace")
        return self.parse_text(text, str(path))

    def parse_text(self, text: str, source_path: str) -> dict[str, Any]:
        lines = text.splitlines()
        objects: list[dict[str, Any]] = []
        program_name: str | None = None
        in_procedure = False

        for idx, line in enumerate(lines, start=1):
            if self._is_comment(line):
                continue
            stripped = line.strip()
            upper = stripped.upper()

            pm = self._PROGRAM_ID_RE.search(stripped)
            if pm:
                program_name = pm.group(1)
                objects.append(
                    {
                        "name": program_name,
                        "type": "program",
                        "line_start": idx,
                        "source_path": source_path,
                    }
                )
                continue

            if "PROCEDURE DIVISION" in upper:
                in_procedure = True
                continue

            if in_procedure:
                # Paragraphs start in Area A (columns 8-11) or line start in free format
                para_match = self._PARAGRAPH_RE.match(stripped)
                if para_match:
                    name = para_match.group(1)
                    if name.upper() not in self._SKIP_PARAGRAPHS and not name.upper().startswith("END-"):
                        objects.append(
                            {
                                "name": name,
                                "type": "paragraph",
                                "line_start": idx,
                                "source_path": source_path,
                            }
                        )

        return {
            "path": source_path,
            "program_id": program_name,
            "raw_text": text,
            "objects": objects,
        }

    def extract_rules(self, tree: dict[str, Any]) -> list[dict[str, Any]]:
        source_path = tree["path"]
        text = tree.get("raw_text", "")
        lines = text.splitlines()
        rules: list[dict[str, Any]] = []
        current_paragraph: str | None = tree.get("program_id")

        for idx, line in enumerate(lines, start=1):
            if self._is_comment(line):
                continue
            stripped = line.strip()
            upper = stripped.upper()

            para_match = self._PARAGRAPH_RE.match(stripped)
            if para_match and para_match.group(1).upper() not in self._SKIP_PARAGRAPHS:
                current_paragraph = para_match.group(1)
                continue

            # Working-storage constants / initial values
            const_match = self._CONSTANT_RE.match(stripped)
            if const_match:
                name, value = const_match.group(1), const_match.group(2).strip()
                raw = f"{name} = {value}"
                rules.append(
                    self._build_rule(
                        "constant",
                        f"Legacy constant/business value {name} at {source_path}:{idx}",
                        source_path,
                        idx,
                        raw,
                        current_paragraph,
                    )
                )
                continue

            if re.match(r"^(MOVE|COMPUTE|ADD|SUBTRACT|MULTIPLY|DIVIDE)\b", upper):
                rules.append(
                    self._build_rule(
                        "calculation",
                        f"Legacy arithmetic/move at {source_path}:{idx}",
                        source_path,
                        idx,
                        stripped,
                        current_paragraph,
                    )
                )
            elif re.match(r"^(IF|EVALUATE|WHEN)\b", upper):
                rules.append(
                    self._build_rule(
                        "decision",
                        f"Legacy conditional logic at {source_path}:{idx}",
                        source_path,
                        idx,
                        stripped,
                        current_paragraph,
                    )
                )
            elif re.match(r"^(PERFORM|CALL)\b", upper):
                rules.append(
                    self._build_rule(
                        "process",
                        f"Legacy program/paragraph invocation at {source_path}:{idx}",
                        source_path,
                        idx,
                        stripped,
                        current_paragraph,
                    )
                )
            elif re.search(r"\b(EXEC\s+SQL|OPEN|FETCH|CLOSE|INSERT|UPDATE|DELETE|SELECT)\b", upper):
                rules.append(
                    self._build_rule(
                        "data_access",
                        f"Legacy data access at {source_path}:{idx}",
                        source_path,
                        idx,
                        stripped,
                        current_paragraph,
                    )
                )

        return rules

    @staticmethod
    def _build_rule(
        rule_type: str,
        description: str,
        source_path: str,
        line: int,
        raw: str,
        object_name: str | None = None,
    ) -> dict[str, Any]:
        return {
            "id": deterministic_rule_id(source_path, line, rule_type, raw),
            "type": rule_type,
            "description": description,
            "raw_snippet": raw,
            "provenance": {
                "source_type": "code",
                "source_path": source_path,
                "line_start": line,
                "line_end": line,
                "object_name": object_name,
                "object_type": "paragraph" if object_name else None,
            },
        }


class JavaScriptParser(LegacyParser):
    """Heuristic parser for JavaScript / Node / Express / React / Mongoose code.

    Extracts Express routes, Mongoose models/schemas, exported handlers/components,
    data access calls, auth/role guards, decision branches, and environment constants.
    """

    _ROUTE_RE = re.compile(
        r"\b(?:router|app)\.(get|post|put|patch|delete|use)\(\s*['\"`]([^'\"`]+)['\"`]",
        re.IGNORECASE | re.DOTALL,
    )
    _MODEL_RE = re.compile(
        r"\bmongoose\.model\(\s*['\"`]([^'\"`]+)['\"`]",
        re.IGNORECASE,
    )
    _SCHEMA_RE = re.compile(
        r"\b(?:const|let|var)\s+(\w+Schema)\s*=\s*new\s+mongoose\.Schema",
        re.IGNORECASE,
    )
    _EXPORT_RE = re.compile(
        r"(?:exports\.(\w+)\s*=|export\s+(?:default\s+)?(?:function|const|class)\s+(\w+))"
    )
    _EXPORT_DEFAULT_ID_RE = re.compile(
        r"^\s*export\s+default\s+([A-Z]\w*)\s*;?\s*$",
        re.MULTILINE,
    )
    _JS_SUFFIXES = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}
    _ENV_RE = re.compile(r"\bprocess\.env\.([A-Z_][A-Z0-9_]*)")
    _DB_ACCESS_RE = re.compile(
        r"\b([A-Z]\w*)\.(find|findById|findOne|findOneAndUpdate|updateMany|updateOne|deleteOne|remove|save|create|populate|aggregate)\s*\("
    )
    _DECISION_RE = re.compile(r"^\s*(?:if|else\s+if|switch|case)\s*[\(\s]")
    _ENUM_RE = re.compile(r"\benum\s*:\s*\[([^\]]+)\]", re.IGNORECASE)
    _AUTH_RE = re.compile(
        r"\b(isSignedIn|isAuthenticated|isAdmin|expressJwt|jwt\.sign|jwt\.verify|createHmac)\b"
    )
    _EXTERNAL_RE = re.compile(
        r"\b(braintree|nodemailer|transporter\.sendMail|fetch\s*\(|axios\.)\b",
        re.IGNORECASE,
    )

    @staticmethod
    def _is_comment(line: str) -> bool:
        stripped = line.strip()
        return not stripped or stripped.startswith("//") or stripped.startswith("/*") or stripped.startswith("*")

    def parse_file(self, path: Path) -> dict[str, Any]:
        text = path.read_text(encoding="utf-8", errors="replace")
        return self.parse_text(text, path.as_posix())

    def parse_text(self, text: str, source_path: str) -> dict[str, Any]:
        if Path(source_path).suffix.lower() not in self._JS_SUFFIXES:
            return {"path": source_path, "raw_text": text, "objects": []}

        objects: list[dict[str, Any]] = []
        seen_objects: set[tuple[str, str, int]] = set()
        lines = text.splitlines()

        def _add_object(name: str, obj_type: str, line_start: int) -> None:
            key = (name, obj_type, line_start)
            if key not in seen_objects:
                seen_objects.add(key)
                objects.append(
                    {
                        "name": name,
                        "type": obj_type,
                        "line_start": line_start,
                        "source_path": source_path,
                    }
                )

        # Full-text scan for single-line and multi-line Express routes
        for rm in self._ROUTE_RE.finditer(text):
            line_no = text[: rm.start()].count("\n") + 1
            if self._is_comment(lines[line_no - 1]):
                continue
            method, route = rm.group(1).upper(), rm.group(2)
            _add_object(f"{method} {route}", "route", line_no)

        # Full-text scan for `export default ComponentName;` React components
        for dm in self._EXPORT_DEFAULT_ID_RE.finditer(text):
            comp_name = dm.group(1)
            decl_match = re.search(
                rf"\b(?:const|let|var|function|class)\s+{re.escape(comp_name)}\b",
                text,
            )
            line_no = (
                text[: decl_match.start()].count("\n") + 1
                if decl_match
                else text[: dm.start()].count("\n") + 1
            )
            _add_object(comp_name, "component", line_no)

        for idx, line in enumerate(lines, start=1):
            if self._is_comment(line):
                continue
            mm = self._MODEL_RE.search(line)
            if mm:
                _add_object(mm.group(1), "model", idx)
            em = self._EXPORT_RE.search(line)
            if em:
                name = em.group(1) or em.group(2)
                if name:
                    _add_object(name, "handler", idx)

        objects.sort(key=lambda o: o["line_start"])
        return {
            "path": source_path,
            "raw_text": text,
            "objects": objects,
        }

    def extract_rules(self, tree: dict[str, Any]) -> list[dict[str, Any]]:
        source_path = tree["path"]
        if Path(source_path).suffix.lower() not in self._JS_SUFFIXES:
            return []

        text = tree.get("raw_text", "")
        lines = text.splitlines()
        rules: list[dict[str, Any]] = []
        current_obj: str | None = None

        # Full-text scan for single-line and multi-line Express routes
        for rm in self._ROUTE_RE.finditer(text):
            line_no = text[: rm.start()].count("\n") + 1
            if self._is_comment(lines[line_no - 1]):
                continue
            method, route = rm.group(1).upper(), rm.group(2)
            snippet = " ".join(rm.group(0).split())
            rules.append(
                self._build_rule(
                    "process",
                    f"Express route {method} {route} at {source_path}:{line_no}",
                    source_path,
                    line_no,
                    snippet,
                    f"{method} {route}",
                    "route",
                )
            )

        for idx, line in enumerate(lines, start=1):
            if self._is_comment(line):
                continue
            stripped = line.strip()

            em = self._EXPORT_RE.search(line)
            if em:
                current_obj = em.group(1) or em.group(2)

            sm = self._SCHEMA_RE.search(line)
            if sm:
                current_obj = sm.group(1)
                rules.append(
                    self._build_rule(
                        "data_access",
                        f"Mongoose schema {current_obj} at {source_path}:{idx}",
                        source_path,
                        idx,
                        stripped,
                        current_obj,
                        "schema",
                    )
                )

            enm = self._ENUM_RE.search(line)
            if enm:
                rules.append(
                    self._build_rule(
                        "constant",
                        f"Domain enum values at {source_path}:{idx}",
                        source_path,
                        idx,
                        stripped,
                        current_obj,
                        "constant",
                    )
                )

            envm = self._ENV_RE.search(line)
            if envm:
                rules.append(
                    self._build_rule(
                        "constant",
                        f"Environment config {envm.group(1)} at {source_path}:{idx}",
                        source_path,
                        idx,
                        stripped,
                        envm.group(1),
                        "env",
                    )
                )

            dbm = self._DB_ACCESS_RE.search(line)
            if dbm and dbm.group(1) not in ("console", "res", "req", "Array", "Object", "JSON", "Promise"):
                rules.append(
                    self._build_rule(
                        "data_access",
                        f"MongoDB query {dbm.group(1)}.{dbm.group(2)} at {source_path}:{idx}",
                        source_path,
                        idx,
                        stripped,
                        current_obj,
                        "query",
                    )
                )

            if self._AUTH_RE.search(line):
                rules.append(
                    self._build_rule(
                        "decision",
                        f"Auth/security rule at {source_path}:{idx}",
                        source_path,
                        idx,
                        stripped,
                        current_obj,
                        "auth",
                    )
                )
            elif self._DECISION_RE.match(line):
                rules.append(
                    self._build_rule(
                        "decision",
                        f"Conditional logic at {source_path}:{idx}",
                        source_path,
                        idx,
                        stripped,
                        current_obj,
                        "branch",
                    )
                )

            if self._EXTERNAL_RE.search(line):
                rules.append(
                    self._build_rule(
                        "process",
                        f"External integration/service call at {source_path}:{idx}",
                        source_path,
                        idx,
                        stripped,
                        current_obj,
                        "integration",
                    )
                )

        return rules

    @staticmethod
    def _build_rule(
        rule_type: str,
        description: str,
        source_path: str,
        line: int,
        raw: str,
        object_name: str | None = None,
        object_type: str | None = None,
    ) -> dict[str, Any]:
        return {
            "id": deterministic_rule_id(source_path, line, rule_type, raw),
            "type": rule_type,
            "description": description,
            "raw_snippet": raw,
            "provenance": {
                "source_type": "code",
                "source_path": source_path,
                "line_start": line,
                "line_end": line,
                "object_name": object_name,
                "object_type": object_type,
            },
        }


PARSERS: dict[str, type[LegacyParser]] = {
    "cobol": CobolParser,
    "javascript": JavaScriptParser,
    "js": JavaScriptParser,
    "mern": JavaScriptParser,
    "node": JavaScriptParser,
    "react": JavaScriptParser,
    "typescript": JavaScriptParser,
    "pl1": StubParser,
    "csharp": StubParser,
    "java": StubParser,
    "vb6": StubParser,
}


def get_parser(language: str | None) -> LegacyParser:
    """Return a parser instance for the configured legacy language."""
    key = (language or "").strip().lower()
    parser_cls = PARSERS.get(key, StubParser)
    return parser_cls()
