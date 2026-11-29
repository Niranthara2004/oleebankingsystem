"""One-time form tokens that prevent accidental duplicate transaction submissions."""

import secrets

from flask import session


def issue_form_token(name: str) -> str:
    """Create a fresh token for a transaction form."""
    token = secrets.token_urlsafe(32)
    session[f"{name}_form_token"] = token
    return token


def consume_form_token(name: str, submitted_token: str) -> bool:
    """Accept a matching token once only, preventing duplicate POST processing."""
    expected_token = session.pop(f"{name}_form_token", None)
    return isinstance(expected_token, str) and secrets.compare_digest(expected_token, submitted_token)
