"""Inventory agent.

Discovers every legacy artefact that must be modernised:
- Source files and their paragraphs/sections/functions
- Database stored procedures, packages, functions, triggers, jobs
- Configuration files, batch jobs, report definitions
- External interfaces (files, queues, screens, APIs)

Outputs a structured inventory JSON used by downstream agents.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from core.db_extractor import extract_database_objects_from_text
from core.parser import get_parser

from .base import AgentResult, BaseAgent, Provenance

_IGNORED_FILENAMES = {"__init__.py", ".DS_Store", "Thumbs.db", "package-lock.json", ".gitignore"}
_IGNORED_SUFFIXES = {".pyc", ".pyo", ".png", ".ico", ".jpg", ".jpeg", ".svg", ".woff", ".woff2", ".map", ".txt"}
_IGNORED_DIRS = {"__pycache__", ".git", "node_modules", "build", ".vscode"}
_DB_SUFFIXES = {".sql", ".ddl", ".pls", ".plb", ".pck", ".prc", ".fnc", ".trg"}


class InventoryAgent(BaseAgent):
    """Scan legacy source and database scripts to build a complete artefact inventory."""

    def run(self, **kwargs) -> AgentResult:
        legacy_config = self.config.get("legacy", {})
        source_paths = [Path(p) for p in legacy_config.get("source_paths", [])]
        db_paths = [Path(p) for p in legacy_config.get("db_script_paths", [])]
        sensitive_paths = [
            Path(p).resolve() for p in legacy_config.get("sensitive_data_paths", [])
        ]
        encoding = legacy_config.get("encoding", "utf-8")
        language = legacy_config.get("language")

        artefacts: list[dict[str, Any]] = []
        errors: list[str] = []
        seen_paths: set[Path] = set()
        skipped_sensitive: list[str] = []

        # --- Database script inventory first (so overlapping source_paths don't duplicate) ---
        for base in db_paths:
            if not base.exists():
                errors.append(f"DB path not found: {base}")
                continue
            for file_path in sorted(base.rglob("*")):
                if not file_path.is_file() or self._should_ignore(file_path):
                    continue
                resolved = file_path.resolve()
                if self._is_sensitive(resolved, sensitive_paths):
                    skipped_sensitive.append(str(file_path))
                    continue
                if resolved in seen_paths:
                    continue
                seen_paths.add(resolved)
                try:
                    artefact = self._inventory_file(
                        file_path, encoding, source_type="db_script", language=language
                    )
                    artefacts.append(artefact)
                except Exception as exc:  # pragma: no cover - defensive
                    errors.append(f"Failed to inventory {file_path}: {exc}")

        # --- Source code inventory ---
        for base in source_paths:
            if not base.exists():
                errors.append(f"Source path not found: {base}")
                continue
            for file_path in sorted(base.rglob("*")):
                if not file_path.is_file() or self._should_ignore(file_path):
                    continue
                resolved = file_path.resolve()
                if self._is_sensitive(resolved, sensitive_paths):
                    skipped_sensitive.append(str(file_path))
                    continue
                if resolved in seen_paths:
                    continue
                seen_paths.add(resolved)
                source_type = (
                    "db_script" if file_path.suffix.lower() in _DB_SUFFIXES else "code"
                )
                try:
                    artefact = self._inventory_file(
                        file_path, encoding, source_type=source_type, language=language
                    )
                    artefacts.append(artefact)
                except Exception as exc:  # pragma: no cover - defensive
                    errors.append(f"Failed to inventory {file_path}: {exc}")

        output_dir = self.outputs_root / "inventory"
        output_dir.mkdir(parents=True, exist_ok=True)

        inventory = {
            "generated_at": self._now_iso(),
            "legacy_language": language,
            "database": legacy_config.get("database"),
            "total_artefacts": len(artefacts),
            "skipped_sensitive": skipped_sensitive,
            "artefacts": artefacts,
            "errors": errors,
        }

        self._write_json(output_dir / "inventory.json", inventory)

        # Human-readable summary
        lines = [f"# Legacy Inventory ({self._now_iso()})", ""]
        lines.append(f"Total artefacts discovered: {len(artefacts)}")
        lines.append(f"Skipped sensitive paths: {len(skipped_sensitive)}")
        lines.append(f"Errors: {len(errors)}")
        lines.append("")
        lines.append("## By type")
        type_counts: dict[str, int] = {}
        for a in artefacts:
            t = a.get("type", "unknown")
            type_counts[t] = type_counts.get(t, 0) + 1
        for t, c in sorted(type_counts.items()):
            lines.append(f"- {t}: {c}")
        lines.append("")
        if artefacts:
            lines.append("## Artefacts")
            for a in artefacts:
                obj_count = len(a.get("objects", []))
                lines.append(
                    f"- `{a['path']}` ({a['type']}, {a['line_count']} lines, {obj_count} object(s))"
                )
            lines.append("")
        lines.append("## Errors")
        if errors:
            for e in errors:
                lines.append(f"- {e}")
        else:
            lines.append("- None")
        (output_dir / "SUMMARY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

        return AgentResult(
            ok=len(errors) == 0,
            agent="inventory_agent",
            inputs=[str(p) for p in source_paths + db_paths],
            outputs=[str(output_dir / "inventory.json"), str(output_dir / "SUMMARY.md")],
            records=artefacts,
            errors=errors,
            metadata={"skipped_sensitive": skipped_sensitive},
        )

    @staticmethod
    def _should_ignore(path: Path) -> bool:
        if path.name in _IGNORED_FILENAMES:
            return True
        if path.suffix.lower() in _IGNORED_SUFFIXES:
            return True
        if any(part in _IGNORED_DIRS for part in path.parts):
            return True
        return False

    @staticmethod
    def _is_sensitive(resolved_path: Path, sensitive_paths: list[Path]) -> bool:
        for sensitive in sensitive_paths:
            if resolved_path == sensitive or sensitive in resolved_path.parents:
                return True
        return False

    def _inventory_file(
        self,
        path: Path,
        encoding: str,
        source_type: str = "code",
        language: str | None = None,
    ) -> dict[str, Any]:
        text = path.read_text(encoding=encoding, errors="replace")
        lines = text.splitlines()

        objects = self._detect_objects(text, str(path), source_type, language)

        return {
            "path": path.as_posix(),
            "type": source_type,
            "size_bytes": path.stat().st_size,
            "line_count": len(lines),
            "encoding": encoding,
            "objects": objects,
            "provenance": Provenance(
                source_type=source_type,
                source_path=path.as_posix(),
            ).__dict__,
        }

    def _detect_objects(
        self,
        text: str,
        source_path: str,
        source_type: str,
        language: str | None = None,
    ) -> list[dict[str, Any]]:
        """Detect top-level objects using core DB extractor or language parser."""
        posix_path = Path(source_path).as_posix()
        if source_type == "db_script":
            extracted = extract_database_objects_from_text(text, posix_path)
            return [
                {
                    "name": obj["name"],
                    "type": "database_object",
                    "object_type": obj["type"],
                    "line_start": obj["line_start"],
                    "line_end": obj["line_end"],
                    "provenance": Provenance(
                        source_type="stored_procedure",
                        source_path=posix_path,
                        line_start=obj["line_start"],
                        line_end=obj["line_end"],
                        object_name=obj["name"],
                        object_type=obj["type"],
                    ).__dict__,
                }
                for obj in extracted
            ]

        parser = get_parser(language)
        if hasattr(parser, "parse_text"):
            tree = parser.parse_text(text, posix_path)
            return [
                {
                    "name": obj["name"],
                    "type": obj["type"],
                    "line_start": obj["line_start"],
                    "provenance": Provenance(
                        source_type="code",
                        source_path=posix_path,
                        line_start=obj["line_start"],
                        object_name=obj["name"],
                        object_type=obj["type"],
                    ).__dict__,
                }
                for obj in tree.get("objects", [])
            ]
        return []


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run inventory agent")
    parser.add_argument("--input", nargs="+", default=None, help="Legacy source paths")
    parser.add_argument("--db", nargs="+", default=None, help="Database script paths")
    parser.add_argument("--output", default=None, help="Output directory")
    args = parser.parse_args()

    agent = InventoryAgent()
    if args.input:
        agent.config["legacy"]["source_paths"] = args.input
    if args.db:
        agent.config["legacy"]["db_script_paths"] = args.db
    if args.output:
        agent.config["output"]["outputs_dir"] = args.output

    result = agent.run()
    print(f"Inventory agent: {'OK' if result.ok else 'FAILED'}")
    print(f"Errors: {result.errors}")
    print(f"Outputs: {result.outputs}")
