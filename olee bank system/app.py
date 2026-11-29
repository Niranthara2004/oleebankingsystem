"""Application entry point for the Stage 1 Olee SecureBank prototype."""

import click
from flask import Flask, g, jsonify, render_template, request
from sqlalchemy import inspect, text

from config import Config
from models.extensions import db
from routes.main import main_bp


def create_app(test_config: dict | None = None) -> Flask:
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config.from_object(Config)
    explicit_secure_cookie = bool(test_config and "SESSION_COOKIE_SECURE" in test_config)
    if test_config is not None:
        app.config.update(test_config)
    if app.config.get("HTTPS_ENABLED") and not explicit_secure_cookie:
        app.config["SESSION_COOKIE_SECURE"] = True

    from security.mariadb_tls import (
        MariaDbTlsError,
        create_mariadb_client_ssl_context,
        is_sqlite_uri,
    )

    if app.config.get("MARIADB_SSL_CA") and not is_sqlite_uri(app.config.get("SQLALCHEMY_DATABASE_URI")):
        try:
            engine_options = dict(app.config.get("SQLALCHEMY_ENGINE_OPTIONS") or {})
            connect_args = dict(engine_options.get("connect_args") or {})
            connect_args["ssl"] = create_mariadb_client_ssl_context(app.config["MARIADB_SSL_CA"])
            engine_options["connect_args"] = connect_args
            app.config["SQLALCHEMY_ENGINE_OPTIONS"] = engine_options
        except MariaDbTlsError as error:
            raise RuntimeError("MariaDB TLS is enabled but is not configured.") from error

    from security.ids import inspect_request, record_forbidden_access, reset_state

    reset_state()

    db.init_app(app)
    # Import models so Flask-SQLAlchemy registers every table before create_all().
    import models  # noqa: F401

    app.register_blueprint(main_bp)

    from routes.auth import auth_bp
    from routes.api_auth import api_auth_bp
    from routes.api_customer import api_customer_bp
    from routes.api_admin import api_admin_bp
    from routes.customer import customer_bp
    from routes.admin import admin_bp
    from routes.frontend import frontend_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(api_auth_bp)
    app.register_blueprint(api_customer_bp)
    app.register_blueprint(api_admin_bp)
    app.register_blueprint(customer_bp)
    app.register_blueprint(admin_bp)
    # Registered last so /login and /register fall through to the React shell
    # without intercepting /api, /auth, /customer, /admin, or /database-test.
    app.register_blueprint(frontend_bp)

    @app.before_request
    def detect_suspicious_input():
        """Run IDS input checks without changing the request outcome."""
        inspect_request()

    @app.errorhandler(403)
    def forbidden(_error):
        """Return a clear response for authenticated but unauthorized users."""
        from security.audit import log_security_event

        record_forbidden_access()
        user = getattr(g, "current_user", None)
        log_security_event(
            event_type="access.denied",
            severity="warning",
            details=request.path,
            user_id=user.id if user is not None else None,
        )
        if request.path.startswith("/api/"):
            return jsonify({"error": "You do not have permission to access this resource."}), 403
        return render_template("errors/403.html"), 403

    @app.cli.command("init-db")
    def init_db() -> None:
        """Create the Stage 2 database tables if they do not already exist."""
        db.create_all()
        click.echo("Database tables created successfully.")

    @app.cli.command("generate-rsa-keys")
    def generate_rsa_keys() -> None:
        """Generate the configured protected RSA-2048 key pair once."""
        from security.signatures import SignatureError, generate_rsa_key_pair

        try:
            generate_rsa_key_pair()
        except SignatureError as error:
            raise click.ClickException(str(error)) from error
        click.echo("RSA-2048 key pair generated successfully.")

    @app.cli.command("generate-tls-cert")
    def generate_tls_cert() -> None:
        """Generate the local self-signed HTTPS certificate once."""
        from security.tls import TlsError, generate_dev_tls_certificate

        try:
            generate_dev_tls_certificate()
        except TlsError as error:
            raise click.ClickException(str(error)) from error
        click.echo("Development TLS certificate generated successfully.")

    @app.cli.command("generate-mariadb-tls")
    def generate_mariadb_tls() -> None:
        """Generate the dedicated local MariaDB CA and server certificate once."""
        from security.mariadb_tls import MariaDbTlsError, generate_mariadb_tls_material

        directory = app.config.get("MARIADB_TLS_DIR")
        passphrase = app.config.get("MARIADB_CA_KEY_PASSPHRASE")
        if not isinstance(directory, str) or not directory:
            raise click.ClickException("MARIADB_TLS_DIR is not configured.")
        if not isinstance(passphrase, str) or not passphrase:
            raise click.ClickException("MARIADB_CA_KEY_PASSPHRASE is not configured.")
        try:
            generate_mariadb_tls_material(directory, passphrase)
        except MariaDbTlsError as error:
            raise click.ClickException(str(error)) from error
        click.echo("MariaDB TLS certificates generated successfully.")

    @app.cli.command("migrate-stage8-signature")
    def migrate_stage8_signature() -> None:
        """Safely add the nullable signature column to an existing transactions table."""
        inspector = inspect(db.engine)
        column_names = {column["name"] for column in inspector.get_columns("transactions")}
        if "signature" in column_names:
            click.echo("Transaction signature column already exists.")
            return
        column_type = "LONGBLOB" if db.engine.dialect.name == "mysql" else "BLOB"
        with db.engine.begin() as connection:
            connection.execute(text(f"ALTER TABLE transactions ADD COLUMN signature {column_type} NULL"))
        click.echo("Transaction signature column added successfully.")

    @app.cli.command("backup-db")
    def backup_db() -> None:
        """Create an encrypted logical backup of the configured MariaDB database."""
        from security.backup import BackupError, backup_database

        try:
            path = backup_database()
        except BackupError as error:
            raise click.ClickException(str(error)) from error
        click.echo(f"Encrypted backup created: {path.name}")

    @app.cli.command("restore-db")
    @click.option("--database", required=True, help="Existing non-live database to import into.")
    @click.option("--file", "backup_file", required=True, help="Encrypted backup file inside backups/.")
    def restore_db(database: str, backup_file: str) -> None:
        """Import an encrypted backup into a separately named existing database."""
        from security.backup import BackupError, restore_database

        try:
            restore_database(database=database, backup_file=backup_file)
        except BackupError as error:
            raise click.ClickException(str(error)) from error
        click.echo("Encrypted backup restored into the specified database.")

    @app.cli.command("seed-demo")
    @click.option("--yes", "assume_yes", is_flag=True, help="Skip the interactive confirmation prompt.")
    @click.option(
        "--allow-unexpected-database",
        is_flag=True,
        help="Allow seeding a database other than the local olee_securebank demo database.",
    )
    def seed_demo(assume_yes: bool, allow_unexpected_database: bool) -> None:
        """Create local demo customers and accounts. CLI only; never an HTTP route."""
        from services.demo_seed import DemoSeedError, EXPECTED_DATABASE_NAME, seed_demo_data

        database_name = app.config.get("DB_NAME") or "unspecified"
        click.echo(f"Target database: {database_name}")
        click.echo("This command creates developer demo customers and accounts only.")
        click.echo("It does not create administrators, transactions, or security-log rows.")
        if not assume_yes:
            click.confirm(
                f"Seed demo data into {database_name!r} (expected {EXPECTED_DATABASE_NAME!r})?",
                abort=True,
            )
        try:
            result = seed_demo_data(allow_unexpected_database=allow_unexpected_database)
        except DemoSeedError as error:
            raise click.ClickException(str(error)) from error
        if result.created_user_emails:
            click.echo("Created demo customers: " + ", ".join(result.created_user_emails))
        if result.reused_user_emails:
            click.echo("Reused demo customers: " + ", ".join(result.reused_user_emails))
        if result.created_account_numbers:
            click.echo("Created demo accounts: " + ", ".join(result.created_account_numbers))
        if result.reused_account_numbers:
            click.echo("Reused demo accounts: " + ", ".join(result.reused_account_numbers))
        if not result.created_anything:
            click.echo("Demo records already existed. No rows were changed.")
        click.echo("Demo password is documented in database/README.md and is not printed here.")

    return app


app = create_app()


if __name__ == "__main__":
    ssl_context = None
    if app.config["HTTPS_ENABLED"]:
        from security.tls import TlsError, create_server_ssl_context

        with app.app_context():
            try:
                ssl_context = create_server_ssl_context()
            except TlsError as error:
                raise SystemExit(f"HTTPS is enabled but TLS is not configured: {error}") from error
    app.run(
        host=app.config["FLASK_HOST"],
        port=app.config["FLASK_PORT"],
        debug=app.config["FLASK_DEBUG"],
        ssl_context=ssl_context,
    )
