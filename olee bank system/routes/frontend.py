"""Serve the production React build as the user-facing UI.

Existing Jinja routes stay registered for compatibility and backend tests.
This module only serves files from frontend/dist and never from keys/, certs/,
backups/, or the Flask static/ directory.
"""

from pathlib import Path

from flask import Blueprint, abort, current_app, send_from_directory


frontend_bp = Blueprint("frontend", __name__)

# First path segments owned by Flask HTML/API/static routes or sensitive dirs.
RESERVED_FIRST_SEGMENTS = frozenset(
    {
        "api",
        "auth",
        "customer",
        "admin",
        "static",
        "backups",
        "assets",
        "keys",
        "certs",
        "database-test",
    }
)


def frontend_dist() -> Path:
    return Path(current_app.root_path) / "frontend" / "dist"


def send_react_index():
    """Return the Vite index.html without exposing anything outside frontend/dist."""
    dist = frontend_dist()
    if not (dist / "index.html").is_file():
        abort(404)
    response = send_from_directory(dist, "index.html")
    response.direct_passthrough = False
    response.headers["Cache-Control"] = "no-cache"
    return response


def _first_segment(path: str) -> str:
    return path.lstrip("/").split("/", 1)[0]


@frontend_bp.get("/assets/<path:filename>")
def react_asset(filename: str):
    """Serve hashed Vite assets from frontend/dist/assets only."""
    response = send_from_directory(frontend_dist() / "assets", filename)
    response.direct_passthrough = False
    return response


@frontend_bp.get("/favicon.svg")
def react_favicon():
    response = send_from_directory(frontend_dist(), "favicon.svg")
    response.direct_passthrough = False
    return response


@frontend_bp.get("/<path:spa_path>")
def react_spa(spa_path: str):
    """Serve the React shell for UI routes that Flask does not already handle."""
    first = _first_segment(spa_path)
    if first in RESERVED_FIRST_SEGMENTS or first.startswith("."):
        abort(404)
    return send_react_index()
