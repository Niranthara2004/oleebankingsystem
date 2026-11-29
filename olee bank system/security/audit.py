"""Best-effort security audit logging for the university prototype.

Routine events use auth.*, access.*, and banking.* types. IDS threshold alerts
keep the ids.* prefix. Audit writes are committed separately from banking
payments and never raise to callers.
"""

from flask import has_request_context, request

from models.extensions import db
from models.security_log import SecurityLog


def _client_ip() -> str | None:
    if not has_request_context():
        return None
    address = request.remote_addr
    if not address:
        return None
    return address[:45]


def _persist_security_log(
    *,
    event_type: str,
    severity: str,
    details: str,
    user_id: int | None,
) -> None:
    log = SecurityLog(
        user_id=user_id,
        event_type=event_type,
        severity=severity,
        ip_address=_client_ip(),
        details=details,
    )
    db.session.add(log)
    db.session.commit()


def log_security_event(
    *,
    event_type: str,
    severity: str,
    details: str = "",
    user_id: int | None = None,
) -> None:
    """Record a routine audit event without affecting the caller’s result."""
    try:
        _persist_security_log(
            event_type=event_type,
            severity=severity,
            details=details,
            user_id=user_id,
        )
    except Exception:
        db.session.rollback()
