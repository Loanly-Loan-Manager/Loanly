"""LOANLY: a Flask app to manage personal loans.

Flask renders the pages with Jinja templates and keeps the data in PostgreSQL
(or SQLite locally).
Run it with:  flask --app loanly run --debug
"""
import os

from flask import Flask, render_template


def _normalize_db_url(raw_url: str | None) -> str | None:
    if not raw_url:
        return None
    url = raw_url.strip()
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql://", 1)
    return url


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)

    is_vercel = os.environ.get("VERCEL") in ("1", "true", "TRUE")
    default_sqlite_path = (
        "/tmp/loanly.sqlite"
        if is_vercel
        else os.path.join(app.instance_path, "loanly.sqlite")
    )

    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-me"),
        DATABASE_URL=(
            os.environ.get("DATABASE_URL")
            or os.environ.get("POSTGRES_URL")
            or os.environ.get("DATABASE_URL_UNPOOLED")
        ),
        DATABASE=os.environ.get("DATABASE_PATH", default_sqlite_path),
        SEED_DEMO_DATA=True,
    )
    if test_config:
        app.config.update(test_config)

    normalized_url = _normalize_db_url(app.config.get("DATABASE_URL"))
    if normalized_url:
        app.config["DATABASE_URL"] = normalized_url

    # Only create a local SQLite directory when not using Postgres.
    # On Vercel, if SQLite is ever used as a fallback, keep it under /tmp.
    if not app.config.get("DATABASE_URL"):
        db_path = app.config["DATABASE"]
        if is_vercel and not db_path.startswith("/tmp"):
            db_path = "/tmp/loanly.sqlite"
            app.config["DATABASE"] = db_path
        db_dir = os.path.dirname(db_path)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)

    from . import db, decorators, filters

    db.init_app(app)
    decorators.init_app(app)
    filters.init_app(app)

    # One blueprint per block, so each person works in their own file.
    from . import admin, applications, auth, client, main

    app.register_blueprint(main.bp)
    app.register_blueprint(auth.bp)
    app.register_blueprint(client.bp)
    app.register_blueprint(applications.bp)
    app.register_blueprint(admin.bp)

    @app.errorhandler(404)
    def not_found(error):
        return render_template(
            "errors/error.html",
            code=404,
            title="Page not found",
            message="The page you are looking for doesn't exist.",
        ), 404

    if not is_vercel:
        with app.app_context():
            db.ensure_db()

    return app