"""Small server-side validation helpers used by authentication forms."""

import re


EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def is_valid_email(email: str) -> bool:
    """Return whether an email has a safe, basic address format."""
    return bool(EMAIL_PATTERN.fullmatch(email)) and len(email) <= 255
