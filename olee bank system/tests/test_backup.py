"""Stage 10D encrypted MariaDB backup tests."""

import base64
import inspect
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from sqlalchemy.engine import URL

from app import create_app
from security import backup as backup_module
from security.backup import (
    BackupError,
    backup_database,
    decrypt_backup,
    encrypt_backup,
    mysqldump_args,
    restore_database,
    validate_restore_database,
)
from security.mariadb_tls import generate_mariadb_tls_material


SAMPLE_DUMP = b"""-- Olee SecureBank logical dump
CREATE TABLE `users` (
  `id` int NOT NULL,
  `email` varchar(255) NOT NULL,
  `password_hash` varchar(255) NOT NULL
);
INSERT INTO `users` VALUES (1,'customer@example.com','$argon2id$v=19$m=65536,t=3,p=4$dummy');
CREATE TABLE `accounts` (
  `id` int NOT NULL
);
CREATE TABLE `transactions` (
  `id` int NOT NULL,
  `description` varchar(255) DEFAULT NULL,
  `signature` longblob
);
INSERT INTO `transactions` VALUES (1,'v1.dGVzdA.dGVzdA',0xABCD1234);
CREATE TABLE `security_logs` (
  `id` int NOT NULL
);
"""

BACKUP_KEY = base64.b64encode(os.urandom(32)).decode("ascii")
OTHER_KEY = base64.b64encode(os.urandom(32)).decode("ascii")


class BackupEncryptionTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-session-secret",
                "SQLALCHEMY_DATABASE_URI": "sqlite://",
                "BACKUP_KEY_BASE64": BACKUP_KEY,
            }
        )
        self.context = self.app.app_context()
        self.context.push()
        self.client = self.app.test_client()

    def tearDown(self):
        self.context.pop()

    def test_backup_encryption_round_trip(self):
        envelope = encrypt_backup(SAMPLE_DUMP)
        self.assertTrue(envelope.startswith("v1."))
        self.assertEqual(decrypt_backup(envelope), SAMPLE_DUMP)

    def test_fresh_nonce_for_different_backups(self):
        first = encrypt_backup(SAMPLE_DUMP)
        second = encrypt_backup(SAMPLE_DUMP)
        self.assertNotEqual(first, second)
        self.assertNotEqual(first.split(".")[1], second.split(".")[1])
        self.assertEqual(decrypt_backup(first), SAMPLE_DUMP)
        self.assertEqual(decrypt_backup(second), SAMPLE_DUMP)

    def test_tampered_backup_fails_authentication(self):
        envelope = encrypt_backup(SAMPLE_DUMP)
        nonce = envelope.split(".")[1]
        tampered = envelope[:-1] + ("A" if envelope[-1] != "A" else "B")
        if tampered.split(".")[1] != nonce:
            tampered = envelope[:-4] + "AAAA"
        with self.assertRaises(BackupError):
            decrypt_backup(tampered)

    def test_wrong_backup_key_fails(self):
        envelope = encrypt_backup(SAMPLE_DUMP)
        self.app.config["BACKUP_KEY_BASE64"] = OTHER_KEY
        with self.assertRaises(BackupError):
            decrypt_backup(envelope)

    def test_backup_key_must_decode_to_exactly_32_bytes(self):
        self.app.config["BACKUP_KEY_BASE64"] = base64.b64encode(os.urandom(16)).decode("ascii")
        with self.assertRaises(BackupError):
            encrypt_backup(SAMPLE_DUMP)
        self.app.config["BACKUP_KEY_BASE64"] = "not-valid-base64!!"
        with self.assertRaises(BackupError):
            encrypt_backup(SAMPLE_DUMP)

    def test_no_flask_route_exposes_backups(self):
        self.assertEqual(self.client.get("/backups/demo.sql.enc").status_code, 404)
        self.assertEqual(self.client.get("/static/../backups/demo.sql.enc").status_code, 404)
        self.assertNotIn("backup-db", [rule.endpoint for rule in self.app.url_map.iter_rules() if rule.endpoint != "static"])

    def test_gitignore_keeps_backup_files_out_of_git(self):
        gitignore = (Path(__file__).resolve().parents[1] / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("backups/*", gitignore)
        self.assertIn("!backups/.gitkeep", gitignore)

    def test_backup_module_uses_dedicated_key_and_verified_tls(self):
        source = inspect.getsource(backup_module)
        self.assertIn("BACKUP_KEY_BASE64", source)
        self.assertNotIn("AES_GCM_KEY_BASE64", source)
        self.assertNotIn("CERT_NONE", source)
        self.assertIn("ssl-verify-server-cert", source)
        self.assertIn("--skip-add-drop-table", source)


class BackupCommandTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.backups = root / "backups"
        self.backups.mkdir()
        self.tls_directory = tempfile.TemporaryDirectory()
        tls_path = Path(self.tls_directory.name)
        generate_mariadb_tls_material(tls_path, "test-mariadb-ca-passphrase")
        self.dump_tool = root / "mysqldump.exe"
        self.mysql_tool = root / "mysql.exe"
        self.dump_tool.write_bytes(b"dummy")
        self.mysql_tool.write_bytes(b"dummy")
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-session-secret",
                "DB_NAME": "olee_securebank",
                "SQLALCHEMY_DATABASE_URI": URL.create(
                    "mysql+pymysql",
                    username="olee_app",
                    password="test-db-password",
                    host="127.0.0.1",
                    port=3306,
                    database="olee_securebank",
                ),
                "MARIADB_SSL_CA": str(tls_path / "ca.pem"),
                "BACKUP_KEY_BASE64": BACKUP_KEY,
                "BACKUPS_DIR": str(self.backups),
                "MYSQLDUMP_PATH": str(self.dump_tool),
                "MYSQL_PATH": str(self.mysql_tool),
            }
        )
        self.context = self.app.app_context()
        self.context.push()

    def tearDown(self):
        self.context.pop()
        self.temp.cleanup()
        self.tls_directory.cleanup()

    def fake_dump(self, sql_path, database):
        self.assertEqual(database, "olee_securebank")
        Path(sql_path).write_bytes(SAMPLE_DUMP)

    def test_mysqldump_args_are_limited_to_the_application_database(self):
        args = mysqldump_args("olee_securebank", Path("dump.sql"))
        self.assertIn("--single-transaction", args)
        self.assertIn("--hex-blob", args)
        self.assertIn("--default-character-set=utf8mb4", args)
        self.assertIn("--skip-add-drop-table", args)
        self.assertIn("--skip-add-locks", args)
        self.assertEqual(args[-1], "olee_securebank")
        self.assertNotIn("--all-databases", args)
        self.assertNotIn("-A", args)
        self.assertTrue(any(part.startswith("--result-file=") for part in args))

    def test_backup_output_uses_sql_enc_and_removes_plaintext(self):
        with patch("security.backup._dump_database_to_file", side_effect=self.fake_dump):
            path = backup_database()
        self.assertTrue(path.name.endswith(".sql.enc"))
        self.assertEqual(path.parent, self.backups.resolve())
        self.assertTrue(path.is_file())
        self.assertFalse(path.read_text(encoding="ascii").lstrip().startswith("-- "))
        self.assertFalse(path.read_text(encoding="ascii").lstrip().upper().startswith("CREATE"))
        self.assertEqual(list(self.backups.glob("*.sql")), [])
        recovered = decrypt_backup(path.read_text(encoding="ascii"))
        self.assertEqual(recovered, SAMPLE_DUMP)

    def test_backup_failure_does_not_leave_plaintext_sql(self):
        written = []

        def failing_dump(sql_path, database):
            path = Path(sql_path)
            path.write_bytes(SAMPLE_DUMP)
            written.append(path)
            raise BackupError("The MariaDB client command failed.")

        with patch("security.backup._dump_database_to_file", side_effect=failing_dump):
            with self.assertRaises(BackupError):
                backup_database()
        self.assertTrue(written)
        self.assertFalse(written[0].exists())
        self.assertEqual(list(self.backups.glob("*.sql")), [])
        self.assertEqual(list(self.backups.glob("*.sql.enc")), [])

    def test_encryption_failure_does_not_leave_plaintext_sql(self):
        written = []

        def recording_dump(sql_path, database):
            path = Path(sql_path)
            path.write_bytes(SAMPLE_DUMP)
            written.append(path)

        with patch("security.backup._dump_database_to_file", side_effect=recording_dump):
            with patch("security.backup.encrypt_backup", side_effect=BackupError("encryption failed")):
                with self.assertRaises(BackupError):
                    backup_database()
        self.assertTrue(written)
        self.assertFalse(written[0].exists())
        self.assertEqual(list(self.backups.glob("*.sql")), [])

    def test_restore_refuses_the_live_database_name(self):
        with self.assertRaises(BackupError) as error:
            restore_database(database="olee_securebank", backup_file="unused.sql.enc")
        self.assertIn("live database", str(error.exception).lower())
        with self.assertRaises(BackupError):
            validate_restore_database("mysql")
        with self.assertRaises(BackupError):
            validate_restore_database("olee_securebank;drop")

    def test_restore_accepts_a_separate_restore_database(self):
        with patch("security.backup._dump_database_to_file", side_effect=self.fake_dump):
            backup_path = backup_database()
        imported = []

        def fake_import(database, plaintext):
            imported.append((database, plaintext))

        with patch("security.backup._restore_database_exists"):
            with patch("security.backup._import_dump", side_effect=fake_import):
                restore_database(database="olee_securebank_restore", backup_file=backup_path.name)
        self.assertEqual(imported[0][0], "olee_securebank_restore")
        self.assertEqual(imported[0][1], SAMPLE_DUMP)

    def test_restore_validates_the_backup_location(self):
        outside = Path(self.temp.name) / "outside.sql.enc"
        outside.write_text("v1.aaa.bbb", encoding="ascii")
        with self.assertRaises(BackupError) as error:
            restore_database(database="olee_securebank_restore", backup_file=str(outside))
        self.assertIn("backups directory", str(error.exception).lower())

    def test_restore_accepts_a_backups_relative_path(self):
        with patch("security.backup._dump_database_to_file", side_effect=self.fake_dump):
            backup_path = backup_database()
        imported = []
        with patch("security.backup._restore_database_exists"):
            with patch("security.backup._import_dump", side_effect=lambda database, plaintext: imported.append(database)):
                restore_database(
                    database="olee_securebank_restore",
                    backup_file=str(Path("backups") / backup_path.name),
                )
        self.assertEqual(imported, ["olee_securebank_restore"])

    def test_dump_does_not_include_env_keys_or_private_material(self):
        with patch("security.backup._dump_database_to_file", side_effect=self.fake_dump):
            path = backup_database()
        recovered = decrypt_backup(path.read_text(encoding="ascii"))
        self.assertNotIn(b".env", recovered)
        self.assertNotIn(b"SECRET_KEY", recovered)
        self.assertNotIn(b"BACKUP_KEY_BASE64", recovered)
        self.assertNotIn(BACKUP_KEY.encode("ascii"), recovered)
        self.assertNotIn(b"AES_GCM_KEY_BASE64", recovered)
        self.assertNotIn(b"BEGIN RSA PRIVATE KEY", recovered)
        self.assertNotIn(b"BEGIN ENCRYPTED PRIVATE KEY", recovered)
        self.assertNotIn(b"BEGIN PRIVATE KEY", recovered)
        self.assertNotIn(b"mysql.user", recovered)
        self.assertIn(b"v1.dGVzdA.dGVzdA", recovered)
        self.assertIn(b"0xABCD1234", recovered)
        self.assertNotIn(b"Private bill reference", recovered)
        self.assertIn(b"$argon2id$", recovered)

    def test_client_invocation_does_not_put_the_password_on_the_command_line(self):
        captured = []

        def fake_run(command, input=None, capture_output=None, timeout=None, check=None):
            captured.append(list(command))
            result_file = None
            for part in command:
                if part.startswith("--result-file="):
                    result_file = Path(part.split("=", 1)[1])
            if result_file is not None:
                result_file.write_bytes(SAMPLE_DUMP)
            return subprocess.CompletedProcess(command, 0, b"1\n", b"")

        with patch("security.backup.subprocess.run", side_effect=fake_run):
            path = backup_database()
        self.assertTrue(path.is_file())
        self.assertTrue(captured)
        for command in captured:
            joined = " ".join(command)
            self.assertNotIn("test-db-password", joined)
            self.assertNotIn("--password", joined.lower())
            self.assertTrue(command[1].startswith("--defaults-extra-file="))
            self.assertNotIn("--all-databases", command)
        option_files = [Path(command[1].split("=", 1)[1]) for command in captured]
        for option_file in option_files:
            self.assertFalse(option_file.exists())


if __name__ == "__main__":
    unittest.main()
