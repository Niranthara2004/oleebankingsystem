"""Tests for Stage 7 AES-256-GCM encryption."""

import base64
import inspect
import os
from pathlib import Path
import tempfile
import unittest

from app import create_app
from models.account import Account
from models.extensions import db
from models.transaction import Transaction
from models.user import User
from security.encryption import EncryptionError, decrypt_text, encrypt_text
from security.passwords import hash_password
from security.signatures import generate_rsa_key_pair
from services.transactions import get_transaction_description, process_account_payment


class EncryptionTests(unittest.TestCase):
    def setUp(self):
        self.key = base64.b64encode(os.urandom(32)).decode("ascii")
        self.key_directory = tempfile.TemporaryDirectory()
        key_directory = Path(self.key_directory.name)
        self.app = create_app({"TESTING": True, "SECRET_KEY": "test-session-secret", "SQLALCHEMY_DATABASE_URI": "sqlite://", "AES_GCM_KEY_BASE64": self.key, "RSA_PRIVATE_KEY_PATH": str(key_directory / "private.pem"), "RSA_PUBLIC_KEY_PATH": str(key_directory / "public.pem"), "RSA_PRIVATE_KEY_PASSPHRASE": "test-private-key-passphrase"})
        self.context = self.app.app_context()
        self.context.push()
        generate_rsa_key_pair()
        db.create_all()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()
        self.key_directory.cleanup()

    def test_ciphertext_differs_from_plaintext_and_decrypts(self):
        plaintext = "Electricity account 9988"
        encrypted = encrypt_text(plaintext)
        self.assertNotEqual(encrypted, plaintext)
        self.assertTrue(encrypted.startswith("v1."))
        self.assertEqual(decrypt_text(encrypted), plaintext)

    def test_each_encryption_uses_a_fresh_nonce(self):
        first = encrypt_text("same sensitive value")
        second = encrypt_text("same sensitive value")
        self.assertNotEqual(first, second)
        self.assertNotEqual(first.split(".")[1], second.split(".")[1])

    def test_tampered_ciphertext_fails_authentication(self):
        encrypted = encrypt_text("sensitive value")
        version, nonce, ciphertext = encrypted.split(".")
        tampered = f"{version}.{nonce}.{ciphertext[:-1]}{'A' if ciphertext[-1] != 'A' else 'B'}"
        with self.assertRaises(EncryptionError):
            decrypt_text(tampered)

    def test_tampered_associated_data_fails_authentication(self):
        encrypted = encrypt_text("sensitive value")
        with self.assertRaises(EncryptionError):
            decrypt_text(encrypted, associated_data=b"tampered-associated-data")

    def test_key_is_loaded_from_configuration_not_hard_coded(self):
        source = inspect.getsource(__import__("security.encryption", fromlist=["*"]))
        self.assertNotIn(self.key, source)
        self.assertIn("AES_GCM_KEY_BASE64", source)

    def test_encrypted_transaction_description_is_stored_and_retrieved(self):
        sender_user = User(full_name="Sender", email="sender@example.com", password_hash=hash_password("SenderPassword!2026"))
        receiver_user = User(full_name="Receiver", email="receiver@example.com", password_hash=hash_password("ReceiverPassword!2026"))
        db.session.add_all([sender_user, receiver_user])
        db.session.flush()
        sender = Account(user_id=sender_user.id, account_number="SENDER1001", balance=50)
        receiver = Account(user_id=receiver_user.id, account_number="RECVR10001", balance=10)
        db.session.add_all([sender, receiver])
        db.session.commit()

        transaction = process_account_payment(user_id=sender_user.id, sender_account_number="SENDER1001", receiver_account_number="RECVR10001", amount="10.00", description="Private bill reference")
        stored = db.session.get(Transaction, transaction.id)
        self.assertNotEqual(stored.description, "Private bill reference")
        self.assertEqual(get_transaction_description(stored), "Private bill reference")

        stored.description = stored.description[:-1] + ("A" if stored.description[-1] != "A" else "B")
        self.assertEqual(get_transaction_description(stored), "Protected transaction detail unavailable.")


if __name__ == "__main__":
    unittest.main()
