"""Human-in-the-Middle (HITL) client approval gate (Lifecycle Stage 5).

Blocks Stage 6 (modernized application development) until a client/stakeholder
explicitly reviews and approves MODERNIZATION_PLAN.md.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .base import AgentResult, BaseAgent


class ApprovalAgent(BaseAgent):
    """Manage and enforce client sign-off for the modernization plan."""

    def run(self, **kwargs: Any) -> AgentResult:
        approval_path = Path(
            kwargs.get("approval_file", self.outputs_root / "plan" / "client_approval.json")
        )
        approve = bool(kwargs.get("approve", False))
        reject = bool(kwargs.get("reject", False))
        actor = kwargs.get("by")
        notes = kwargs.get("notes")

        if approval_path.exists():
            record = json.loads(approval_path.read_text(encoding="utf-8"))
        else:
            record = {
                "status": "pending",
                "approved_by": None,
                "approved_at": None,
                "notes": "No modernization plan approval record found yet.",
            }

        if approve:
            if not actor:
                raise ValueError("--by <client-name> is required to approve the plan")
            record.update(
                {
                    "status": "approved",
                    "approved_by": actor,
                    "approved_at": self._now_iso(),
                    "notes": notes or "Client approved modernization plan.",
                }
            )
            self._write_json(approval_path, record)
        elif reject:
            record.update(
                {
                    "status": "rejected",
                    "approved_by": actor or "unknown",
                    "approved_at": self._now_iso(),
                    "notes": notes or "Client requested revisions to modernization plan.",
                }
            )
            self._write_json(approval_path, record)

        approved = record.get("status") == "approved" and bool(record.get("approved_by"))
        errors = (
            []
            if approved
            else [
                f"Client approval gate BLOCKED (status={record.get('status')}). "
                "Review outputs/plan/MODERNIZATION_PLAN.md and approve before Stage 6."
            ]
        )

        return AgentResult(
            ok=approved,
            agent="approval_agent",
            inputs=[approval_path.as_posix()],
            outputs=[approval_path.as_posix()],
            records=[record],
            errors=errors,
            metadata={"approved": approved},
        )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Client HITL approval gate")
    parser.add_argument("--config", default="project.config.json")
    parser.add_argument("--approve", action="store_true", help="Approve the modernization plan")
    parser.add_argument("--reject", action="store_true", help="Reject the modernization plan")
    parser.add_argument("--by", default=None, help="Client/approver name")
    parser.add_argument("--notes", default=None, help="Approval/rejection notes")
    args = parser.parse_args()

    res = ApprovalAgent(config_path=args.config).run(
        approve=args.approve,
        reject=args.reject,
        by=args.by,
        notes=args.notes,
    )
    print(f"Approval gate: {'APPROVED' if res.ok else 'BLOCKED'}")
    print(json.dumps(res.records[0], indent=2))
    raise SystemExit(0 if res.ok else 1)
