"""Stage 1 routes: application status and database connectivity."""

from flask import Blueprint, render_template
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from models.extensions import db
from routes.frontend import send_react_index


main_bp = Blueprint("main", __name__)


@main_bp.get("/")
def home():
    """Serve the production React UI as the public application homepage."""
    return send_react_index()


@main_bp.get("/database-test")
def database_test():
    """Run a minimal, read-only connection check against MariaDB."""
    try:
        db.session.execute(text("SELECT 1"))
        return render_template("database_test.html", connected=True), 200
    except SQLAlchemyError:
        # Do not expose database credentials or internal connection details.
        return render_template("database_test.html", connected=False), 503
