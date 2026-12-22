"""Who is logged in, and decorators to protect routes.

Every request loads the logged-in user into `g.user` (a sqlite3.Row or None).

    @bp.route("/dashboard")
    @client_required
    def dashboard():
        ...  # g.user is a client here

    @bp.route("/admin")
    @admin_required
    def overview():
        ...  # g.user is an admin here
"""
import functools
import hmac
import secrets

from flask import abort, g, redirect, request, session, url_for

from .db import get_db


def load_logged_in_user():
    user_id = session.get("user_id")
    g.user = None
    if user_id is not None:
        g.user = get_db().execute(
            "SELECT * FROM users WHERE id = ? AND is_deleted = 0", (user_id,)
        ).fetchone()


def home_for(user):
    """Where a user lands after logging in."""
    return url_for("admin.overview") if user["role"] == "admin" else url_for("client.dashboard")


def csrf_token():
    """Return a per-session token for forms that perform sensitive actions."""
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


def validate_csrf_token():
    expected = session.get("csrf_token", "")
    submitted = request.form.get("csrf_token", "")
    if not expected or not submitted or not hmac.compare_digest(expected, submitted):
        abort(400)


def login_required(view):
    @functools.wraps(view)
    def wrapped(**kwargs):
        if g.user is None:
            return redirect(url_for("auth.login", next=request.path))
        return view(**kwargs)

    return wrapped


def client_required(view):
    """Only clients. An admin who opens a client page is sent to the admin portal."""

    @functools.wraps(view)
    @login_required
    def wrapped(**kwargs):
        if g.user["role"] != "client":
            return redirect(home_for(g.user))
        return view(**kwargs)

    return wrapped


def admin_required(view):
    """Only admins. A client who opens an admin page is sent to their dashboard."""

    @functools.wraps(view)
    @login_required
    def wrapped(**kwargs):
        if g.user["role"] != "admin":
            return redirect(home_for(g.user))
        return view(**kwargs)

    return wrapped


def init_app(app):
    app.before_request(load_logged_in_user)
