"""SQLite connection, schema creation and the `flask init-db` command."""
import sqlite3

import click
from flask import current_app, g


def get_db():
    """Return the SQLite connection for the current request (rows behave like dicts)."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(seed=True):
    """Create every table from scratch and, by default, load the demo data."""
    db = get_db()
    with current_app.open_resource("schema.sql") as f:
        db.executescript(f.read().decode("utf8"))
    if seed:
        from .seed import load_demo_data

        load_demo_data(db)
    db.commit()


def ensure_db():
    """Create the database on first start, so a fresh clone or deploy works right away."""
    db = get_db()
    exists = db.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'users'"
    ).fetchone()
    if not exists:
        init_db(seed=current_app.config["SEED_DEMO_DATA"])
    columns = {row["name"] for row in db.execute("PRAGMA table_info(users)")}
    if "is_deleted" not in columns:
        db.execute(
            "ALTER TABLE users ADD COLUMN is_deleted INTEGER NOT NULL DEFAULT 0"
            " CHECK (is_deleted IN (0, 1))"
        )
    db.execute(
        "CREATE TABLE IF NOT EXISTS account_deletion_requests ("
        " id INTEGER PRIMARY KEY AUTOINCREMENT,"
        " user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,"
        " status TEXT NOT NULL DEFAULT 'Pending'"
        " CHECK (status IN ('Pending', 'Approved', 'Rejected')),"
        " created_at TEXT NOT NULL,"
        " reviewed_at TEXT,"
        " reviewed_by INTEGER REFERENCES users (id) ON DELETE SET NULL,"
        " admin_note TEXT NOT NULL DEFAULT ''"
        ")"
    )
    db.execute(
        "CREATE INDEX IF NOT EXISTS idx_deletion_requests_status_created"
        " ON account_deletion_requests (status, created_at)"
    )
    db.commit()
    close_db()


@click.command("init-db")
@click.option("--empty", is_flag=True, help="Create the tables without demo data.")
def init_db_command(empty):
    """Delete all data and recreate the database."""
    init_db(seed=not empty)
    click.echo("Database initialized" + (" (empty)." if empty else " with demo data."))


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
