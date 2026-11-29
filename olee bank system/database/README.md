# Stage 1 local MariaDB setup

Start the **MySQL** module in the XAMPP Control Panel. Then, using a local MariaDB administrator only for initial setup, create the application database and least-privilege account:

```sql
CREATE DATABASE olee_securebank CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'olee_app'@'localhost' IDENTIFIED BY 'choose-a-strong-local-password';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, REFERENCES ON olee_securebank.* TO 'olee_app'@'localhost';
FLUSH PRIVILEGES;
```

Place the database name, user name, and password in `.env`. The Flask application uses the `mysql+pymysql` SQLAlchemy driver and the `olee_app` account; it does not use the MySQL root account during normal operation.

At this stage no application tables are created. Visit `/database-test` after starting the application to run `SELECT 1` and verify connectivity.

## Stage 2: create the schema

After activating the virtual environment and configuring `.env`, create the four Stage 2 tables with:

```powershell
flask --app app init-db
```

The command is safe to re-run: it creates missing tables but does not drop or alter existing tables.

## Stage 8: transaction signatures

After configuring the RSA values in `.env` and generating the local key pair, add the nullable signature column to an existing MariaDB database with:

```powershell
flask --app app migrate-stage8-signature
```

This is additive only: it does not drop or alter existing transaction data.

## Stage 9A: local HTTPS/TLS

This stage enables HTTPS for the local Flask prototype. It does **not** change the MariaDB connection; encrypted database connections are Stage 9B.

The local certificate is **self-signed** and intended only for the university demo. It is not publicly trusted.

1. Set `HTTPS_ENABLED=true` and the TLS paths/passphrase in `.env`.
2. Generate the certificate once:

```powershell
flask --app app generate-tls-cert
```

3. Start the HTTPS server with:

```powershell
python app.py
```

Open `https://127.0.0.1:5000/`. Your browser will show a certificate warning; continue only for this local prototype. HSTS is not enabled in this stage.

## Stage 9B: Flask → MariaDB TLS

This is separate from Stage 9A.

| Path | Protocol |
|---|---|
| Browser → Flask | HTTPS (Flask certificate in `certs/`) |
| Flask → MariaDB | TLS (MariaDB CA/server files under `C:\xampp\mysql\tls`) |

Do not reuse the Flask HTTPS certificate or the Apache certificate for MariaDB.

### Certificate locations

These files are outside the Flask source tree:

- `C:\xampp\mysql\tls\ca.pem` — local MariaDB CA (Flask uses this to verify the server)
- `C:\xampp\mysql\tls\ca-key.pem` — encrypted CA private key
- `C:\xampp\mysql\tls\server-cert.pem` — MariaDB server certificate (`localhost` and `127.0.0.1`)
- `C:\xampp\mysql\tls\server-key.pem` — MariaDB server private key

The original XAMPP `my.ini` was copied to `C:\xampp\mysql\bin\my.ini.bak-stage9b` before TLS was enabled.

### Restart XAMPP MariaDB

After changing `C:\xampp\mysql\bin\my.ini`, stop and start the MySQL module in the XAMPP Control Panel, or:

```powershell
& C:\xampp\mysql\bin\mysqladmin.exe -u root shutdown
Start-Process -FilePath "C:\xampp\mysql\bin\mysqld.exe" -ArgumentList '--defaults-file=C:\xampp\mysql\bin\my.ini','--standalone' -WindowStyle Hidden
```

### How Flask connects

Set `MARIADB_SSL_CA=C:\xampp\mysql\tls\ca.pem` in `.env`. SQLAlchemy/PyMySQL then uses a TLS context with certificate verification and hostname/IP checking (`DB_HOST=127.0.0.1` is in the server certificate SAN).

`olee_app` is configured with `REQUIRE SSL`, so that account cannot use a plaintext connection. MariaDB 10.4 does not support `require_secure_transport`.

### How to verify TLS

As the application user, a live Flask connection should report a non-empty cipher and version:

```sql
SHOW STATUS LIKE 'Ssl_version';
SHOW STATUS LIKE 'Ssl_cipher';
SHOW VARIABLES LIKE 'have_ssl';
```

`have_ssl` should be `YES`. `Ssl_version` and `Ssl_cipher` must not be empty for the Flask session.

### Local prototype limitations

The MariaDB CA is self-signed and is not in the Windows trust store. Flask trusts it only because `MARIADB_SSL_CA` points at `ca.pem`. Traffic is local (`127.0.0.1`). phpMyAdmin and other non-TLS clients can still connect as users that do not `REQUIRE SSL` (for example `root`).

## Stage 10B: application-level IDS

This is a small in-process detector for the local prototype. It is not Snort/Suricata and it does not lock accounts or change banking responses.

Alerts are written to `security_logs` **only when a threshold is crossed**. Routine audit logging is Stage 10C. Administrators can review alerts on `/admin/activity`.

| Event | Key | Window | Threshold | Severity | `event_type` |
|---|---|---|---|---|---|
| Failed logins | IP + normalized email | 10 minutes | 5 | warning | `ids.failed_login_threshold` |
| Failed logins | IP + normalized email | 10 minutes | 10 | critical | `ids.failed_login_threshold` |
| HTTP 403 | IP + user/session | 10 minutes | 3 | warning | `ids.forbidden_access_threshold` |
| Login POST burst | IP | 1 minute | 20 | warning | `ids.auth_burst` |
| Suspicious input | IP + path | 10 minutes | 1 | warning | `ids.suspicious_input` |

Passwords, hashes, session cookies, and cryptographic keys are never inspected or stored. Query strings are not stored; `request.path` is used in alert details.

Counters are **in-memory** and reset when the Flask process restarts or the debug reloader reloads the app. Each threshold produces one alert per window, not one row per extra request.

## Stage 10C: security audit logging

Routine authentication, authorization, and banking events are written to the existing `security_logs` table through `security/audit.py`. This is separate from Stage 10B IDS alerts:

| Prefix | Meaning |
|---|---|
| `ids.*` | IDS threshold alerts |
| `auth.*`, `access.*`, `banking.*` | Routine audit events |

Audit writes are best-effort: each event is committed on its own, and a failed insert is rolled back without changing the already-decided login, logout, 403, or banking result. Payment processing still commits inside `process_account_payment()`; audit logging happens afterwards in the route.

`/admin/activity` shows `event_type`, `severity`, `created_at`, `ip_address`, and `details`. Passwords, hashes, session cookies, cryptographic keys, query strings, and decrypted payment text are not stored.

## Stage 10D: backup and recovery

This stage creates an **encrypted logical backup** of `olee_securebank` only. It is not offsite disaster recovery. Restoring the database without `.env`, `BACKUP_KEY_BASE64`, the AES transaction key, and the RSA/TLS key files does **not** produce a working application.

### Backup

MariaDB must be running. `BACKUP_KEY_BASE64` must be a Base64-encoded 32-byte key in `.env` (separate from `AES_GCM_KEY_BASE64`).

```powershell
flask --app app backup-db
```

`olee_app` cannot lock tables, so dumps also use `--skip-add-locks` so restore SQL does not contain `LOCK TABLES`.
3. Encrypts the dump with AES-256-GCM (`olee-securebank:backup:v1` associated data).
4. Writes `backups/olee_securebank_YYYYMMDD_HHMMSS.sql.enc`.
5. Deletes the plaintext temporary SQL and the short-lived MySQL option file.

The envelope format is `v1.<base64 nonce>.<base64 ciphertext+tag>`. A `.sql.enc` file is not readable as SQL.

Backup contents are application schema and rows only (`users`, `accounts`, `transactions`, `security_logs`), including ciphertext descriptions, RSA signature blobs, Argon2id hashes, and audit/IDS rows. The dump does **not** include `.env`, AES/backup keys, RSA or TLS private keys, `mysql.user`, or other XAMPP databases.

Git already ignores `backups/*` except `backups/.gitkeep`. Flask does not serve this directory.

### Safe restore (separate database only)

The restore command **never** imports into the live `DB_NAME` (`olee_securebank`). It never runs `DROP DATABASE` or `CREATE DATABASE`. Create the side database once as a MariaDB administrator:

```sql
CREATE DATABASE olee_securebank_restore CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, REFERENCES
  ON olee_securebank_restore.* TO 'olee_app'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, REFERENCES
  ON olee_securebank_restore.* TO 'olee_app'@'127.0.0.1';
FLUSH PRIVILEGES;
```

Then:

```powershell
flask --app app restore-db --database olee_securebank_restore --file backups\olee_securebank_YYYYMMDD_HHMMSS.sql.enc
```

The file must already be inside `backups/`. The restore database must already exist. After import, compare table lists and row counts with the live database. Transaction descriptions must remain ciphertext (`v1....`). Do not copy the restore database over `olee_securebank` during testing.

Live recovery after real data loss is a **manual administrator** procedure (stop Flask, recreate the live database as admin, restore, start Flask). There is no Flask command that overwrites `olee_securebank`.

## Stage 9: local demo customers and accounts

Developer workstations can load a small, clearly labelled demo dataset so a live demonstration can use real Flask APIs (login, dashboard, transfer, bill payment). This is a **CLI-only** command. There is no HTTP route.

```powershell
flask --app app seed-demo --yes
```

The command:

- Creates missing demo customers with Argon2id password hashes.
- Creates missing demo accounts with controlled starting balances.
- Reuses existing demo rows and does **not** overwrite names, hashes, or balances.
- Does **not** create an administrator.
- Does **not** insert transactions or security-log rows. Perform a live transfer/bill during the demonstration so AES-256-GCM and RSA signatures are produced by `process_account_payment()`.
- Refuses to run when `DB_NAME` is not `olee_securebank`, unless `--allow-unexpected-database` is passed.

Demo customers (local university prototype only):

| Email | Role |
| --- | --- |
| `demo.customer1@example.local` | customer |
| `demo.customer2@example.local` | customer |

Development password (hashed before storage; the CLI never prints it): `DemoCustomer!2026`

Optional override: set `DEMO_SEED_PASSWORD` in the shell environment for the seed process only. Do not put this password in React, `.env` application secrets, or logs.

Demo accounts created when missing:

| Account number | Owner | Type | Starting balance |
| --- | --- | --- | --- |
| `DEMOC1CURR01` | demo.customer1 | current | 1500.00 |
| `DEMOC1SAVE01` | demo.customer1 | savings | 350.00 |
| `DEMOC2CURR01` | demo.customer2 | current | 250.00 |
| `DEMOBILL001` | demo.customer2 | current | 25.00 |

Use `DEMOC1CURR01` as the sender, `DEMOC2CURR01` as the transfer receiver, and `DEMOBILL001` as the bill payee.

Existing live users and the existing administrator are left unchanged.

### Limitations

- Local, on-demand CLI only; no scheduled offsite copies.
- Encrypted backups are only as strong as `BACKUP_KEY_BASE64` and access to this machine.
- `olee_app` cannot create or drop databases; restore needs a pre-created side database and grants.
- IDS in-memory counters are not in the backup.
- A `.sql` file is not “secure” by itself; this prototype encrypts dumps because they still contain personal and audit data.
