"""Transaction model for transfers between two accounts."""

from datetime import datetime

from models.extensions import db


class Transaction(db.Model):
    """A recorded movement of money from one account to another."""

    __tablename__ = "transactions"
    __table_args__ = (
        db.CheckConstraint("amount > 0", name="ck_transactions_positive_amount"),
        db.CheckConstraint(
            "sender_account_id <> receiver_account_id",
            name="ck_transactions_different_accounts",
        ),
        db.CheckConstraint(
            "status IN ('pending', 'completed', 'failed')",
            name="ck_transactions_valid_status",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(36), nullable=False, unique=True, index=True)
    sender_account_id = db.Column(
        db.Integer,
        db.ForeignKey("accounts.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    receiver_account_id = db.Column(
        db.Integer,
        db.ForeignKey("accounts.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    amount = db.Column(db.Numeric(15, 2), nullable=False)
    description = db.Column(db.String(255), nullable=True)
    signature = db.Column(db.LargeBinary, nullable=True)
    status = db.Column(db.String(20), nullable=False, default="pending", index=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)

    sender_account = db.relationship(
        "Account", foreign_keys=[sender_account_id], back_populates="sent_transactions"
    )
    receiver_account = db.relationship(
        "Account", foreign_keys=[receiver_account_id], back_populates="received_transactions"
    )
