"""Explicit approval gate for remote write operations."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import uuid4


@dataclass(frozen=True, slots=True)
class PendingWrite:
    approval_id: str
    repository: str
    operation: str
    summary: str
    created_at: str


class ApprovalGate:
    """Creates one-time approval records; no write is authorized by default."""

    def __init__(self) -> None:
        self._pending: dict[str, PendingWrite] = {}
        self._approved: set[str] = set()

    def request(self, repository: str, operation: str, summary: str) -> PendingWrite:
        if not all(value.strip() for value in (repository, operation, summary)):
            raise ValueError("repository, operation and summary must not be empty")
        item = PendingWrite(
            approval_id=str(uuid4()), repository=repository, operation=operation,
            summary=summary, created_at=datetime.now(timezone.utc).isoformat(),
        )
        self._pending[item.approval_id] = item
        return item

    def approve(self, approval_id: str, *, user_confirmed: bool) -> bool:
        if not user_confirmed or approval_id not in self._pending:
            return False
        self._approved.add(approval_id)
        return True

    def consume(self, approval_id: str) -> PendingWrite:
        if approval_id not in self._approved:
            raise PermissionError("This GitHub write has not been explicitly approved")
        self._approved.remove(approval_id)
        return self._pending.pop(approval_id)
