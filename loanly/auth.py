"""Authentication routes: log in, log out and register."""
import re
import sqlite3

from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from .db import get_db
from .decorators import home_for

bp = Blueprint("auth", __name__)

# Deliberately simple server-side email format check. Email ownership/verification
# is outside the scope of this application, but malformed addresses are rejected.
_EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def _safe_next(target):
    """Only follow `next` to a page of this site, never to another domain."""
    if target and target.startswith("/") and not target.startswith("//"):
        return target
    return None


def _render_register(form, errors, status=200):
    """Render registration again while preserving non-password form values."""
    return render_template(
        "auth/register.html",
        form=form,
        errors=errors,
        error=next(iter(errors.values()), None),
    ), status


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
    """Create a client account, store only a password hash, and sign them in."""
    if g.user is not None:
        return redirect(home_for(g.user))

    if request.method == "GET":
        return _render_register({}, {})

    form = {
        "first_name": request.form.get("first_name", "").strip(),
        "last_name": request.form.get("last_name", "").strip(),
        "email": request.form.get("email", "").strip().lower(),
        "terms": request.form.get("terms") == "on",
    }
    password = request.form.get("password", "")
    confirm_password = request.form.get("confirm_password", "")
    errors = {}

    if not form["first_name"]:
        errors["first_name"] = "Enter your first name."
    if not form["last_name"]:
        errors["last_name"] = "Enter your last name."
    if not form["email"]:
        errors["email"] = "Enter your email address."
    elif not _EMAIL_RE.fullmatch(form["email"]):
        errors["email"] = "Enter a valid email address."
    if len(password) < 8:
        errors["password"] = "Your password must be at least 8 characters long."
    if password != confirm_password:
        errors["confirm_password"] = "Passwords do not match."
    if not form["terms"]:
        errors["terms"] = "You must accept the terms and conditions."

    db = get_db()
    if "email" not in errors:
        existing_user = db.execute(
            "SELECT id FROM users WHERE email = ?", (form["email"],)
        ).fetchone()
        if existing_user is not None:
            errors["email"] = "An account with this email address already exists."

    if errors:
        return _render_register(form, errors)

    try:
        cursor = db.execute(
            "INSERT INTO users (role, first_name, last_name, email, password_hash) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                "client",
                form["first_name"],
                form["last_name"],
                form["email"],
                generate_password_hash(password),
            ),
        )
        db.commit()
    except sqlite3.IntegrityError:
        # Also handle the unlikely case where another request registers the
        # same email between the duplicate check and the INSERT.
        db.rollback()
        errors["email"] = "An account with this email address already exists."
        return _render_register(form, errors)

    session.clear()
    session["user_id"] = cursor.lastrowid
    flash("Your account has been created. Welcome to LOANLY!", "success")
    return redirect(url_for("client.dashboard"))
