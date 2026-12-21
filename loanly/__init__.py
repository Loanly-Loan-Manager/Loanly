"""LOANLY: a Flask app to manage personal loans.

Flask renders the pages with Jinja templates and keeps the data in SQLite.
Run it with:  flask --app loanly run --debug
"""
import os

from flask import Flask


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-me"),
        DATABASE=os.environ.get("DATABASE_PATH", os.path.join(app.instance_path, "loanly.sqlite")),
        SEED_DEMO_DATA=True,
    )
    if test_config:
        app.config.update(test_config)

    db_dir = os.path.dirname(app.config["DATABASE"])
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)

    from . import db, decorators, filters

    db.init_app(app)
    decorators.init_app(app)
    filters.init_app(app)

    with app.app_context():
        db.ensure_db()

    return app
