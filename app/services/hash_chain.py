"""SHA-256 hash-chain receipts for meeting ingest / extract / approve (SafeO audit idea)."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from sqlalchemy.orm import Session

from app.models import AuditEvent


GENESIS = "0" * 64


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes((text or "").encode("utf-8"))


def last_hash(db: Session, meeting_id: int | None) -> str:
    q = db.query(AuditEvent).filter(AuditEvent.event_type == "hash_chain")
    if meeting_id is not None:
        q = q.filter(AuditEvent.meeting_id == meeting_id)
    row = q.order_by(AuditEvent.id.desc()).first()
    if not row:
        return GENESIS
    try:
        detail = json.loads(row.detail or "{}")
        return detail.get("content_hash") or GENESIS
    except json.JSONDecodeError:
        return GENESIS


def append_chain(
    db: Session,
    *,
    meeting_id: int | None,
    event: str,
    payload: dict[str, Any],
    correlation_id: str | None = None,
) -> dict[str, str]:
    """Append a tamper-evident hash-chain audit event. Returns {prev_hash, content_hash}."""
    from app.audit import log_event, new_correlation_id

    prev = last_hash(db, meeting_id)
    body = {
        "event": event,
        "payload": payload,
        "prev_hash": prev,
    }
    canon = json.dumps(body, sort_keys=True, default=str)
    content_hash = sha256_text(canon)
    receipt = {"prev_hash": prev, "content_hash": content_hash, "event": event}
    log_event(
        db,
        event_type="hash_chain",
        detail={**receipt, "payload": payload},
        meeting_id=meeting_id,
        correlation_id=correlation_id or new_correlation_id(),
    )
    return receipt


def verify_chain(db: Session, meeting_id: int) -> dict[str, Any]:
    """Recompute chain links for a meeting; report breaks."""
    rows = (
        db.query(AuditEvent)
        .filter(AuditEvent.meeting_id == meeting_id, AuditEvent.event_type == "hash_chain")
        .order_by(AuditEvent.id.asc())
        .all()
    )
    prev = GENESIS
    ok = True
    checked = 0
    for row in rows:
        try:
            detail = json.loads(row.detail or "{}")
        except json.JSONDecodeError:
            ok = False
            break
        expected_prev = detail.get("prev_hash")
        content_hash = detail.get("content_hash")
        payload = detail.get("payload") or {}
        body = {"event": detail.get("event"), "payload": payload, "prev_hash": expected_prev}
        canon = json.dumps(body, sort_keys=True, default=str)
        recomputed = sha256_text(canon)
        if expected_prev != prev or recomputed != content_hash:
            ok = False
            break
        prev = content_hash
        checked += 1
    return {"ok": ok, "links": checked, "tip": prev if checked else GENESIS}
