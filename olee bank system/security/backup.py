"""Encrypted MariaDB backup and safe restore for the local university prototype.

Logical dumps use XAMPP mysqldump over verified TLS. AES-256-GCM protects the
dump file with a dedicated backup key. Restore never targets the live database.
"""

from __future__ import annotations

import base64
import binascii
import os
import re
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from flask import current_app
from sqlalchemy.engine import URL, make_url


BACKUP_AAD = b"olee-securebank:backup:v1"
NONCE_LENGTH = 12
ENVELOPE_VERSION = "v1"
APPLICATION_TABLES = ("users", "accounts", "transactions", "security_logs")
UNSAFE_DATABASE_NAMES = frozenset(
    {
        "mysql",
        "information_schema",
        "performance_schema",
        "sys",
        "phpmyadmin",
        "test",
        "tmp",
    }
)
SAFE_DATABASE_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,63}$")
UNSAFE_SQL = re.compile(
    rb"(?is)\b(drop\s+database|create\s+database|drop\s+table|drop\s+user|create\s+user)\b"
)
DEFAULT_MYSQLDUMP = Path(r"C:\xampp\mysql\bin\mysqldump.exe")
DEFAULT_MYSQL = Path(r"C:\xampp\mysql\bin\mysql.exe")


class BackupError(Exception):
    """A safe backup or restore failure that does not disclose secrets."""


def _load_backup_key() -> bytes:
    encoded_key = current_app.config.get("BACKUP_KEY_BASE64")
    if not isinstance(encoded_key, str) or not encoded_key:
        raise BackupError("Backup encryption is not configured.")
    try:
        key = base64.b64decode(encoded_key, validate=True)
    except (binascii.Error, ValueError):
        raise BackupError("Backup encryption is not configured.") from None
    if len(key) != 32:
        raise BackupError("Backup encryption is not configured.")
    return key


def encrypt_backup(plaintext: bytes) -> str:
    """Encrypt a logical dump with AES-256-GCM and a dedicated backup key."""
    if not isinstance(plaintext, (bytes, bytearray)) or not plaintext:
        raise BackupError("The database dump is empty.")
    nonce = os.urandom(NONCE_LENGTH)
    ciphertext_and_tag = AESGCM(_load_backup_key()).encrypt(nonce, bytes(plaintext), BACKUP_AAD)
    return ".".join(
        (
            ENVELOPE_VERSION,
            base64.b64encode(nonce).decode("ascii"),
            base64.b64encode(ciphertext_and_tag).decode("ascii"),
        )
    )


def decrypt_backup(envelope: str) -> bytes:
    """Verify and decrypt an AES-256-GCM backup envelope."""
    try:
        version, encoded_nonce, encoded_ciphertext = envelope.split(".")
        if version != ENVELOPE_VERSION:
            raise ValueError
        nonce = base64.b64decode(encoded_nonce, validate=True)
        ciphertext_and_tag = base64.b64decode(encoded_ciphertext, validate=True)
        if len(nonce) != NONCE_LENGTH:
            raise ValueError
        return AESGCM(_load_backup_key()).decrypt(nonce, ciphertext_and_tag, BACKUP_AAD)
    except (AttributeError, ValueError, binascii.Error, InvalidTag):
        raise BackupError("The backup file could not be decrypted.") from None


def _database_url() -> URL:
    uri = current_app.config.get("SQLALCHEMY_DATABASE_URI")
    if uri is None:
        raise BackupError("The database connection is not configured.")
    if isinstance(uri, URL):
        return uri
    return make_url(str(uri))


def live_database_name() -> str:
    """Return the configured live application database name."""
    uri = _database_url()
    if str(uri.drivername).startswith("sqlite"):
        raise BackupError("MariaDB backup is not configured.")
    name = uri.database or current_app.config.get("DB_NAME")
    if not isinstance(name, str) or not name:
        raise BackupError("MariaDB backup is not configured.")
    return name


def backups_directory() -> Path:
    configured = current_app.config.get("BACKUPS_DIR")
    if isinstance(configured, str) and configured:
        directory = Path(configured)
    else:
        directory = Path(current_app.root_path) / "backups"
    directory.mkdir(parents=True, exist_ok=True)
    return directory.resolve()


def resolve_backup_file(path_value: str) -> Path:
    """Accept only regular .sql.enc files stored in the backups directory."""
    if not isinstance(path_value, str) or not path_value:
        raise BackupError("The backup file is not inside the backups directory.")
    backups = backups_directory()
    raw = Path(path_value)
    candidates = []
    if raw.is_absolute():
        candidates.append(raw)
    else:
        candidates.append(Path.cwd() / raw)
        candidates.append(backups / raw)
        candidates.append(backups / raw.name)
    resolved = None
    for candidate in candidates:
        try:
            item = candidate.resolve()
        except OSError:
            continue
        if item.is_file() and not item.is_symlink():
            resolved = item
            break
    if resolved is None:
        raise BackupError("The backup file is not inside the backups directory.")
    try:
        resolved.relative_to(backups)
    except ValueError:
        raise BackupError("The backup file is not inside the backups directory.") from None
    if not resolved.name.endswith(".sql.enc"):
        raise BackupError("The backup file is not a recognised encrypted dump.")
    return resolved


def validate_restore_database(database: str) -> str:
    """Reject the live database and other unsafe restore targets."""
    if not isinstance(database, str) or not SAFE_DATABASE_NAME.fullmatch(database):
        raise BackupError("The restore database name is not allowed.")
    if database.lower() in UNSAFE_DATABASE_NAMES:
        raise BackupError("The restore database name is not allowed.")
    if database.lower() == live_database_name().lower():
        raise BackupError("Restore into the live database is not allowed.")
    return database


def _option_value(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _client_option_contents(*, username: str, password: str, host: str, port: int, ssl_ca: str) -> str:
    return "\n".join(
        (
            "[client]",
            f"user={_option_value(username)}",
            f"password={_option_value(password)}",
            f"host={_option_value(host)}",
            f"port={port}",
            f"ssl-ca={_option_value(ssl_ca.replace(chr(92), '/'))}",
            "ssl-verify-server-cert=ON",
            "",
        )
    )


def _secure_delete(path: Path | None) -> None:
    if path is None:
        return
    try:
        if path.is_file():
            size = path.stat().st_size
            with open(path, "r+b", buffering=0) as handle:
                handle.seek(0)
                handle.write(os.urandom(size) if size else b"\x00")
                handle.flush()
                os.fsync(handle.fileno())
            path.unlink()
    except OSError:
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass


def _mysqldump_path() -> Path:
    configured = current_app.config.get("MYSQLDUMP_PATH")
    if isinstance(configured, str) and configured:
        return Path(configured)
    return DEFAULT_MYSQLDUMP


def _mysql_path() -> Path:
    configured = current_app.config.get("MYSQL_PATH")
    if isinstance(configured, str) and configured:
        return Path(configured)
    return DEFAULT_MYSQL


def _require_executable(path: Path) -> Path:
    if not path.is_file():
        raise BackupError("The MariaDB client tool is not available.")
    return path


def _tls_ca_path() -> str:
    ssl_ca = current_app.config.get("MARIADB_SSL_CA")
    if not isinstance(ssl_ca, str) or not ssl_ca or not Path(ssl_ca).is_file():
        raise BackupError("MariaDB TLS is not configured.")
    return ssl_ca


def mysqldump_args(database: str, result_file: Path) -> list[str]:
    """Return mysqldump arguments after --defaults-extra-file."""
    return [
        "--single-transaction",
        "--hex-blob",
        "--default-character-set=utf8mb4",
        "--skip-add-drop-table",
        "--skip-add-locks",
        f"--result-file={result_file}",
        database,
    ]


def _invoke_client(executable: Path, extra_args: list[str], *, stdin: bytes | None = None) -> None:
    """Run mysqldump/mysql with credentials in a short-lived option file."""
    uri = _database_url()
    username = uri.username
    password = uri.password
    host = uri.host or "127.0.0.1"
    port = int(uri.port or 3306)
    if not username or password is None:
        raise BackupError("The database connection is not configured.")
    option_path: Path | None = None
    handle = None
    try:
        handle = tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            suffix=".cnf",
            prefix="olee-mysql-",
            delete=False,
        )
        handle.write(
            _client_option_contents(
                username=username,
                password=password,
                host=host,
                port=port,
                ssl_ca=_tls_ca_path(),
            )
        )
        handle.close()
        option_path = Path(handle.name)
        command = [
            str(_require_executable(executable)),
            f"--defaults-extra-file={option_path}",
            *extra_args,
        ]
        if any(part.lower() == "--all-databases" or part.lower() == "-a" for part in command):
            raise BackupError("The dump command is not allowed.")
        if any("=" in part and part.lower().startswith("--password") for part in command):
            raise BackupError("The dump command is not allowed.")
        completed = subprocess.run(
            command,
            input=stdin,
            capture_output=True,
            timeout=120,
            check=False,
        )
        if completed.returncode != 0:
            raise BackupError("The MariaDB client command failed.")
    finally:
        if handle is not None and not handle.closed:
            handle.close()
        _secure_delete(option_path)


def _assert_application_dump(plaintext: bytes) -> None:
    if UNSAFE_SQL.search(plaintext):
        raise BackupError("The dump contains disallowed SQL statements.")
    lowered = plaintext.lower()
    for table in APPLICATION_TABLES:
        marker = f"create table `{table}`".encode("ascii")
        if marker not in lowered:
            raise BackupError("The dump is missing required application tables.")


def _dump_database_to_file(sql_path: Path, database: str) -> None:
    _invoke_client(_mysqldump_path(), mysqldump_args(database, sql_path))


def _restore_database_exists(database: str) -> None:
    try:
        _invoke_client(
            _mysql_path(),
            [
                "--default-character-set=utf8mb4",
                "--batch",
                "--skip-column-names",
                f"--database={database}",
                "-e",
                "SELECT 1",
            ],
        )
    except BackupError:
        raise BackupError("The restore database does not exist.") from None


def _import_dump(database: str, plaintext: bytes) -> None:
    _invoke_client(
        _mysql_path(),
        ["--default-character-set=utf8mb4", f"--database={database}"],
        stdin=plaintext,
    )


def backup_database() -> Path:
    """Dump the live application database and write an encrypted backup file."""
    _load_backup_key()
    database = live_database_name()
    configured_name = current_app.config.get("DB_NAME")
    if isinstance(configured_name, str) and configured_name and configured_name != database:
        raise BackupError("The dump target does not match the configured database.")
    _tls_ca_path()
    _require_executable(_mysqldump_path())

    sql_path: Path | None = None
    try:
        handle = tempfile.NamedTemporaryFile(
            mode="wb",
            suffix=".sql",
            prefix="olee-dump-",
            delete=False,
        )
        handle.close()
        sql_path = Path(handle.name)
        _dump_database_to_file(sql_path, database)
        plaintext = sql_path.read_bytes()
        _assert_application_dump(plaintext)
        envelope = encrypt_backup(plaintext)
        destination = backups_directory() / (
            f"{database}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.sql.enc"
        )
        if destination.exists():
            destination = backups_directory() / (
                f"{database}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S_%f')}.sql.enc"
            )
        destination.write_text(envelope, encoding="ascii")
        return destination
    except Exception:
        if sql_path is not None:
            _secure_delete(sql_path)
            sql_path = None
        raise
    finally:
        _secure_delete(sql_path)


def restore_database(*, database: str, backup_file: str) -> None:
    """Decrypt a backup and import it into an existing non-live database."""
    target = validate_restore_database(database)
    source = resolve_backup_file(backup_file)
    _tls_ca_path()
    _require_executable(_mysql_path())
    _restore_database_exists(target)
    plaintext = decrypt_backup(source.read_text(encoding="ascii"))
    _assert_application_dump(plaintext)
    sql_path: Path | None = None
    try:
        handle = tempfile.NamedTemporaryFile(
            mode="wb",
            suffix=".sql",
            prefix="olee-restore-",
            delete=False,
        )
        handle.write(plaintext)
        handle.close()
        sql_path = Path(handle.name)
        _import_dump(target, plaintext)
    except Exception:
        if sql_path is not None:
            _secure_delete(sql_path)
            sql_path = None
        raise
    finally:
        _secure_delete(sql_path)
