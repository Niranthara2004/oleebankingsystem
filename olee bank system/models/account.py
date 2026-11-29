"""Bank account model."""

from datetime import datetime

from models.extensions import db


class Account(db.Model):
    """A bank account owned by one user."""

    __tablename__ = "accounts"
    __table_args__ = (
        db.CheckConstraint("balance >= 0", name="ck_accounts_non_negative_balance"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    account_number = db.Column(db.String(20), nullable=False, unique=True, index=True)
    account_type = db.Column(db.String(30), nullable=False, default="current")
    balance = db.Column(db.Numeric(15, 2), nullable=False, default=0)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    user = db.relationship("User", back_populates="accounts")
    sent_transactions = db.relationship(
        "Transaction",
        foreign_keys="Transaction.sender_account_id",
        back_populates="sender_account",
        lazy=True,
    )
    received_transactions = db.relationship(
        "Transaction",
        foreign_keys="Transaction.receiver_account_id",
        back_populates="receiver_account",
        lazy=True,
    )
