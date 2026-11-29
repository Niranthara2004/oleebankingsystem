"""Security audit event model."""

from datetime import datetime

from models.extensions import db


class SecurityLog(db.Model):
    """A security-relevant application event, optionally linked to a user."""

    __tablename__ = "security_logs"
    __table_args__ = (
        db.CheckConstraint(
            "severity IN ('info', 'warning', 'critical')",
            name="ck_security_logs_valid_severity",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    event_type = db.Column(db.String(100), nullable=False, index=True)
    severity = db.Column(db.String(20), nullable=False, default="info")
    ip_address = db.Column(db.String(45), nullable=True)
    details = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)

    user = db.relationship("User", back_populates="security_logs")
