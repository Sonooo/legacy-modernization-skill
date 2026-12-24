"""Database object extraction.

Extracts stored procedures, packages, functions, triggers, and jobs from
database scripts. Extend per database dialect (Oracle PL/SQL, T-SQL, Db2 SQL PL, ...).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

DB_OBJECT_PATTERN = re.compile(
    r"^\s*(?:CREATE\s+(?:OR\s+REPLACE\s+)?|REPLACE\s+)"
    r"(PROCEDURE|FUNCTION|PACKAGE(?:\s+BODY)?|TRIGGER)\s+"
    r"(?:[\w\"]+\.)?(\"?\w+\"?)",
    re.IGNORECASE | re.MULTILINE,
)


def extract_database_objects(path: Path, encoding: str = "utf-8") -> list[dict[str, Any]]:
    text = path.read_text(encoding=encoding, errors="replace")
    return extract_database_objects_from_text(text, str(path))


def extract_database_objects_from_text(
    text: str, source_path: str = ""
) -> list[dict[str, Any]]:
    objects: list[dict[str, Any]] = []
    lines = text.splitlines()

    for match in DB_OBJECT_PATTERN.finditer(text):
        obj_type = re.sub(r"\s+", "_", match.group(1).upper())
        obj_name = match.group(2).strip('"')
        start_line = text[: match.start()].count("\n") + 1
        end_line = _find_object_end_line(lines, start_line, obj_name)
        objects.append(
            {
                "name": obj_name,
                "type": obj_type,
                "line_start": start_line,
                "line_end": end_line,
                "source_path": source_path,
            }
        )

    return objects


def _find_object_end_line(lines: list[str], start_line: int, obj_name: str) -> int:
    """Find the END <name>; line for a DB object, falling back to end of file."""
    end_re = re.compile(rf"^\s*END(?:\s+{re.escape(obj_name)})?\s*;", re.IGNORECASE)
    for idx in range(start_line, len(lines)):
        if end_re.match(lines[idx]):
            return idx + 1
    return len(lines)
