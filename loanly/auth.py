"""Block 2 – Auth: log in, log out and register.

Log in and log out already work (the base needs them so everyone can test their pages).
"""
from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from .db import get_db
from .decorators import home_for

bp = Blueprint("auth", __name__)


def _safe_next(target):
    """Only follow `next` to a page of this site, never to another domain."""
    if target and target.startswith("/") and not target.startswith("//"):
        return target
    return None


@bp.route("/login", methods=("GET", "POST"))
def login():
    if g.user is not None:
        return redirect(home_for(g.user))

    error = None
    email = ""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user is None or not check_password_hash(user["password_hash"], password):
            error = "The email or password is incorrect. Please try again."
        else:
            session.clear()
            session["user_id"] = user["id"]
            return redirect(_safe_next(request.args.get("next")) or home_for(user))

    return render_template("auth/login.html", error=error, email=email), (401 if error else 200)


@bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


@bp.route("/register", methods=("GET", "POST"))
def register():
    """TODO (block 2): create the account.

    On POST:
      - read first_name, last_name, email, password, confirm_password, terms from request.form
      - validate on the server (required fields, valid email, password >= 8 chars,
        passwords match, terms checked, email not already used)
      - INSERT INTO users (role, first_name, last_name, email, password_hash)
        with generate_password_hash(password) and role 'client'
      - log the user in (session["user_id"]) and redirect to client.dashboard
      - if something is wrong, render the form again with the errors
    """
    if g.user is not None:
        return redirect(home_for(g.user))
    if request.method == "POST":
        flash("Sign up is not connected yet (block 2).", "warning")
        return redirect(url_for("auth.register"))
    return render_template("auth/register.html")
