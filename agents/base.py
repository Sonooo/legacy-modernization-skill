"""Base class for all modernization agents.

Agents follow a consistent contract:
  - load configuration
  - read inputs from disk or previous agent outputs
  - produce structured outputs under outputs/
  - record provenance (source file, line, rule id) for every extracted item
  - surface business clarification questions when legacy intent is unclear
"""

from __future__ import annotations

import json
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


@dataclass
class AgentResult:
    ok: bool
    agent: str
    inputs: list[str]
    outputs: list[str]
    records: list[dict[str, Any]] = field(default_factory=list)
    questions: list[dict[str, Any]] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class Provenance:
    """Where a piece of legacy information came from."""
    source_type: str   # "code", "stored_procedure", "job", "config", "report"
    source_path: str
    line_start: int | None = None
    line_end: int | None = None
    object_name: str | None = None
    object_type: str | None = None  # "paragraph", "section", "procedure", "function", "package"


class BaseAgent(ABC):
    def __init__(self, config_path: str = "project.config.json") -> None:
        self.config_path = Path(config_path)
        self.config = self._load_config()
        self.project_root = Path.cwd()
        self.outputs_root = Path(self.config.get("output", {}).get("outputs_dir", "./outputs"))

    def _load_config(self) -> dict[str, Any]:
        if not self.config_path.exists():
            raise FileNotFoundError(f"Config not found: {self.config_path}")
        with self.config_path.open("r", encoding="utf-8") as fh:
            return json.load(fh)

    def _write_json(self, path: Path, data: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, default=str)

    def _read_json(self, path: Path) -> Any:
        with path.open("r", encoding="utf-8") as fh:
            return json.load(fh)

    def _now_iso(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def _new_id(self) -> str:
        return str(uuid.uuid4())

    @abstractmethod
    def run(self, **kwargs: Any) -> AgentResult:
        """Execute the agent. Subclasses implement this."""
        raise NotImplementedError
