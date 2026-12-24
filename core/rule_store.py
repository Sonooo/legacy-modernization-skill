"""In-memory / file-backed business rule store.

Used by agents to read, update, and query the rule catalogue with coverage
status and modern equivalents.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class RuleStore:
    def __init__(self, rules_path: Path) -> None:
        self.rules_path = Path(rules_path)
        self._meta: dict[str, Any] = {}
        self._rules: list[dict[str, Any]] = self._load()

    def _load(self) -> list[dict[str, Any]]:
        if not self.rules_path.exists():
            return []
        data = json.loads(self.rules_path.read_text(encoding="utf-8"))
        self._meta = {k: v for k, v in data.items() if k != "rules"}
        return data.get("rules", [])

    def save(self) -> None:
        self.rules_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            **self._meta,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "total_rules": len(self._rules),
            "rules": self._rules,
        }
        self.rules_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def all(self) -> list[dict[str, Any]]:
        return list(self._rules)

    def by_id(self, rule_id: str) -> dict[str, Any] | None:
        for r in self._rules:
            if r["id"] == rule_id:
                return r
        return None

    def set_coverage(self, rule_id: str, status: str) -> bool:
        rule = self.by_id(rule_id)
        if not rule:
            return False
        rule["coverage_status"] = status
        self.save()
        return True

    def set_modern_equivalent(self, rule_id: str, modern_equivalent: str) -> bool:
        rule = self.by_id(rule_id)
        if not rule:
            return False
        rule["modern_equivalent"] = modern_equivalent
        self.save()
        return True

    def uncovered(self) -> list[dict[str, Any]]:
        return [
            r
            for r in self._rules
            if r.get("coverage_status") not in ("covered", "migrated", "deprecated")
        ]

    def without_provenance(self) -> list[dict[str, Any]]:
        return [
            r
            for r in self._rules
            if not r.get("provenance", {}).get("source_path")
        ]
