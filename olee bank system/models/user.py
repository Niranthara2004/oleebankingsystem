"""User model for customers and administrators."""

from datetime import datetime

from models.extensions import db


class User(db.Model):
    """A person permitted to use the prototype banking system."""

    __tablename__ = "users"
    __table_args__ = (
        db.CheckConstraint(
            "role IN ('customer', 'administrator')", name="ck_users_valid_role"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), nullable=False, unique=True, index=True)
    # Reserved for an Argon2id hash in Stage 4; plaintext passwords are never stored.
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="customer")
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    accounts = db.relationship("Account", back_populates="user", lazy=True)
    security_logs = db.relationship("SecurityLog", back_populates="user", lazy=True)
