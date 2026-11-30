from __future__ import annotations

import json
import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.models import AuditEvent


def new_correlation_id() -> str:
    return uuid.uuid4().hex[:16]


def log_event(
    db: Session,
    *,
    event_type: str,
    detail: Any = "",
    meeting_id: int | None = None,
    correlation_id: str | None = None,
    success: bool = True,
) -> AuditEvent:
    if not isinstance(detail, str):
        detail = json.dumps(detail, default=str)
    row = AuditEvent(
        meeting_id=meeting_id,
        correlation_id=correlation_id or new_correlation_id(),
        event_type=event_type,
        detail=detail,
        success=success,
    )
    db.add(row)
    db.flush()
    return row