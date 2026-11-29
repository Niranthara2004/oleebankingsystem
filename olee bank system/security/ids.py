"""Application-level IDS for the local Olee SecureBank prototype.

Detection is in-process and in-memory. Counters reset when the application
restarts or the Flask debug reloader creates a new process. Stage 10B writes
threshold alerts only; routine audit logging is Stage 10C.
"""

from collections import defaultdict, deque
from datetime import datetime, timedelta
import re

from flask import g, request, session

from models.extensions import db
from models.security_log import SecurityLog


FAILED_LOGIN_WINDOW = timedelta(minutes=10)
FORBIDDEN_WINDOW = timedelta(minutes=10)
AUTH_BURST_WINDOW = timedelta(minutes=1)
ALERT_SUPPRESS_WINDOW = timedelta(minutes=10)

FAILED_LOGIN_WARNING_THRESHOLD = 5
FAILED_LOGIN_CRITICAL_THRESHOLD = 10
FORBIDDEN_WARNING_THRESHOLD = 3
AUTH_BURST_WARNING_THRESHOLD = 20

PASSWORD_FIELD_NAMES = frozenset(
    {
        "password",
        "confirm_password",
        "current_password",
        "new_password",
        "old_password",
        "pass",
        "pwd",
    }
)

SUSPICIOUS_PATTERNS = (
    re.compile(r"union\s+select", re.IGNORECASE),
    re.compile(r"or\s+['\"]?1['\"]?\s*=\s*['\"]?1", re.IGNORECASE),
    re.compile(r"drop\s+table", re.IGNORECASE),
    re.compile(r";\s*drop\s+", re.IGNORECASE),
    re.compile(r"<\s*script", re.IGNORECASE),
    re.compile(r"javascript\s*:", re.IGNORECASE),
    re.compile(r"onerror\s*=", re.IGNORECASE),
    re.compile(r"onload\s*=", re.IGNORECASE),
    re.compile(r"document\.cookie", re.IGNORECASE),
)

_failed_logins: dict[tuple[str, str], deque[datetime]] = defaultdict(deque)
_forbidden: dict[tuple[str, str], deque[datetime]] = defaultdict(deque)
_login_posts: dict[str, deque[datetime]] = defaultdict(deque)
_emitted: dict[tuple[str, str], datetime] = {}


def reset_state() -> None:
    """Clear in-memory counters. Used when a process or test app starts."""
    _failed_logins.clear()
    _forbidden.clear()
    _login_posts.clear()
    _emitted.clear()


def _now() -> datetime:
    return datetime.utcnow()


def _client_ip() -> str:
    return (request.remote_addr or "unknown")[:45]


def _prune(events: deque[datetime], now: datetime, window: timedelta) -> int:
    cutoff = now - window
    while events and events[0] < cutoff:
        events.popleft()
    return len(events)


def _already_emitted(alert_key: str, threshold_name: str, now: datetime, window: timedelta) -> bool:
    emitted_at = _emitted.get((alert_key, threshold_name))
    return emitted_at is not None and now - emitted_at < window


def _mark_emitted(alert_key: str, threshold_name: str, now: datetime) -> None:
    _emitted[(alert_key, threshold_name)] = now


def _current_user_id() -> int | None:
    user = getattr(g, "current_user", None)
    if user is not None and getattr(user, "id", None) is not None:
        return user.id
    user_id = session.get("user_id")
    return user_id if isinstance(user_id, int) else None


def _emit_alert(*, event_type: str, severity: str, details: str, user_id: int | None = None) -> None:
    """Persist a threshold alert without changing the caller’s HTTP response."""
    log = SecurityLog(
        user_id=user_id,
        event_type=event_type,
        severity=severity,
        ip_address=_client_ip(),
        details=details,
    )
    db.session.add(log)
    db.session.commit()


def record_login_post() -> None:
    """Count every POST to the login view for authentication-burst detection."""
    now = _now()
    ip_address = _client_ip()
    events = _login_posts[ip_address]
    events.append(now)
    count = _prune(events, now, AUTH_BURST_WINDOW)
    alert_key = f"auth-burst:{ip_address}"
    if count < AUTH_BURST_WARNING_THRESHOLD or _already_emitted(
        alert_key, "warning", now, AUTH_BURST_WINDOW
    ):
        return
    _emit_alert(
        event_type="ids.auth_burst",
        severity="warning",
        details="Repeated login POST requests exceeded the prototype burst threshold.",
        user_id=_current_user_id(),
    )
    _mark_emitted(alert_key, "warning", now)


def record_failed_login(email: str) -> None:
    """Count a failed credential check. Alert only when a threshold is crossed."""
    normalized_email = email.strip().lower()
    now = _now()
    ip_address = _client_ip()
    key = (ip_address, normalized_email)
    events = _failed_logins[key]
    events.append(now)
    count = _prune(events, now, FAILED_LOGIN_WINDOW)
    alert_key = f"failed-login:{ip_address}:{normalized_email}"

    if count >= FAILED_LOGIN_CRITICAL_THRESHOLD and not _already_emitted(
        alert_key, "critical", now, FAILED_LOGIN_WINDOW
    ):
        _emit_alert(
            event_type="ids.failed_login_threshold",
            severity="critical",
            details=f"Failed login critical threshold ({FAILED_LOGIN_CRITICAL_THRESHOLD}) in 10 minutes for {normalized_email}.",
            user_id=_current_user_id(),
        )
        _mark_emitted(alert_key, "critical", now)
        return

    if count >= FAILED_LOGIN_WARNING_THRESHOLD and not _already_emitted(
        alert_key, "warning", now, FAILED_LOGIN_WINDOW
    ):
        _emit_alert(
            event_type="ids.failed_login_threshold",
            severity="warning",
            details=f"Failed login warning threshold ({FAILED_LOGIN_WARNING_THRESHOLD}) in 10 minutes for {normalized_email}.",
            user_id=_current_user_id(),
        )
        _mark_emitted(alert_key, "warning", now)


def record_forbidden_access() -> None:
    """Count HTTP 403 responses. Alert only when the threshold is crossed."""
    now = _now()
    ip_address = _client_ip()
    user_id = _current_user_id()
    identity = str(user_id) if user_id is not None else "anonymous"
    key = (ip_address, identity)
    events = _forbidden[key]
    events.append(now)
    count = _prune(events, now, FORBIDDEN_WINDOW)
    alert_key = f"forbidden:{ip_address}:{identity}"
    if count < FORBIDDEN_WARNING_THRESHOLD or _already_emitted(
        alert_key, "warning", now, FORBIDDEN_WINDOW
    ):
        return
    _emit_alert(
        event_type="ids.forbidden_access_threshold",
        severity="warning",
        details=f"Repeated unauthorized access (HTTP 403) exceeded {FORBIDDEN_WARNING_THRESHOLD} in 10 minutes.",
        user_id=user_id,
    )
    _mark_emitted(alert_key, "warning", now)


def _is_suspicious(value: str) -> bool:
    return any(pattern.search(value) for pattern in SUSPICIOUS_PATTERNS)


def inspect_request() -> None:
    """Detect obvious SQLi/XSS-style input without reading password fields."""
    candidates = [request.path]
    for key, value in request.args.items(multi=True):
        if key.lower() in PASSWORD_FIELD_NAMES:
            continue
        candidates.append(key)
        candidates.append(value)
    for key in request.form:
        if key.lower() in PASSWORD_FIELD_NAMES:
            continue
        candidates.append(key)
        candidates.append(request.form.get(key, ""))

    if not any(_is_suspicious(item) for item in candidates if isinstance(item, str)):
        return

    now = _now()
    ip_address = _client_ip()
    path = request.path
    alert_key = f"suspicious:{ip_address}:{path}"
    if _already_emitted(alert_key, "warning", now, ALERT_SUPPRESS_WINDOW):
        return
    _emit_alert(
        event_type="ids.suspicious_input",
        severity="warning",
        details=f"Suspicious input pattern detected on path {path}.",
        user_id=_current_user_id(),
    )
    _mark_emitted(alert_key, "warning", now)
