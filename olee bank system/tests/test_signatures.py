"""Stage 8 RSA-2048 and transaction-signature tests."""

import base64
from decimal import Decimal
import os
from pathlib import Path
import tempfile
import unittest

from app import create_app
from models.account import Account
from models.extensions import db
from models.transaction import Transaction
from models.user import User
from security.passwords import hash_password
from security.signatures import (
    generate_rsa_key_pair,
    load_private_key,
    load_public_key,
    verify_transaction_signature,
)
from services.transactions import process_account_payment


class SignatureTests(unittest.TestCase):
    def setUp(self):
        self.key_directory = tempfile.TemporaryDirectory()
        key_directory = Path(self.key_directory.name)
        self.private_path = key_directory / "private.pem"
        self.public_path = key_directory / "public.pem"
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-session-secret",
                "SQLALCHEMY_DATABASE_URI": "sqlite://",
                "AES_GCM_KEY_BASE64": base64.b64encode(os.urandom(32)).decode("ascii"),
                "RSA_PRIVATE_KEY_PATH": str(self.private_path),
                "RSA_PUBLIC_KEY_PATH": str(self.public_path),
                "RSA_PRIVATE_KEY_PASSPHRASE": "test-private-key-passphrase",
            }
        )
        self.context = self.app.app_context()
        self.context.push()
        generate_rsa_key_pair()
        db.create_all()
        self.sender_user = User(full_name="Sender", email="sender@example.com", password_hash=hash_password("SenderPassword!2026"))
        self.receiver_user = User(full_name="Receiver", email="receiver@example.com", password_hash=hash_password("ReceiverPassword!2026"))
        db.session.add_all([self.sender_user, self.receiver_user])
        db.session.flush()
        self.sender = Account(user_id=self.sender_user.id, account_number="SENDER1001", balance=Decimal("100.00"))
        self.receiver = Account(user_id=self.receiver_user.id, account_number="RECVR10001", balance=Decimal("20.00"))
        db.session.add_all([self.sender, self.receiver])
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()
        self.key_directory.cleanup()

    def create_transaction(self):
        return process_account_payment(
            user_id=self.sender_user.id,
            sender_account_number="SENDER1001",
            receiver_account_number="RECVR10001",
            amount="10.00",
            description="Private payment reference",
        )

    def test_generated_key_pair_is_rsa_2048(self):
        self.assertEqual(load_private_key().key_size, 2048)
        self.assertEqual(load_public_key().key_size, 2048)

    def test_valid_transaction_signature_verifies(self):
        transaction = self.create_transaction()
        self.assertIsNotNone(transaction.signature)
        self.assertTrue(verify_transaction_signature(transaction))

    def test_modified_signed_fields_fail_verification(self):
        transaction = self.create_transaction()
        original_amount = transaction.amount
        original_sender = transaction.sender_account_id
        original_receiver = transaction.receiver_account_id
        original_reference = transaction.reference

        transaction.amount = Decimal("50.00")
        self.assertFalse(verify_transaction_signature(transaction))
        transaction.amount = original_amount
        transaction.sender_account_id = original_receiver
        self.assertFalse(verify_transaction_signature(transaction))
        transaction.sender_account_id = original_sender
        transaction.receiver_account_id = original_sender
        self.assertFalse(verify_transaction_signature(transaction))
        transaction.receiver_account_id = original_receiver
        transaction.reference = "tampered-reference"
        self.assertFalse(verify_transaction_signature(transaction))

    def test_missing_and_malformed_signatures_fail_safely(self):
        transaction = self.create_transaction()
        transaction.signature = None
        self.assertFalse(verify_transaction_signature(transaction))
        transaction.signature = b"not-a-valid-rsa-signature"
        self.assertFalse(verify_transaction_signature(transaction))

    def test_private_key_is_not_stored_in_database_or_exposed_to_frontend(self):
        transaction = self.create_transaction()
        database_columns = {column.name for column in Transaction.__table__.columns}
        self.assertNotIn("private_key", database_columns)
        self.assertNotEqual(transaction.signature, self.private_path.read_bytes())

        client = self.app.test_client()
        with client.session_transaction() as session:
            session["user_id"] = self.sender_user.id
            session["user_role"] = "customer"
        response = client.get("/customer/transactions")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(self.private_path.read_bytes(), response.data)


if __name__ == "__main__":
    unittest.main()
