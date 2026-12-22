
"""Authentication routes: log in, log out, register and reset passwords."""
import re
import sqlite3

import psycopg
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from .db import get_db
from .decorators import home_for

bp = Blueprint("auth", __name__)

_EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def _get_reset_serializer():
    return URLSafeTimedSerializer(
        current_app.config["SECRET_KEY"],
        salt="password-reset",
    )


def _generate_reset_token(email):
    return _get_reset_serializer().dumps(email)


def _verify_reset_token(token, max_age=1800):
    try:
        return _get_reset_serializer().loads(token, max_age=max_age)
    except (BadSignature, SignatureExpired):
        return None


def _safe_next(target):
    if target and target.startswith("/") and not target.startswith("//"):
        return target
    return None


def _render_register(form, errors, status=200):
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

        user = get_db().execute(
            "SELECT * FROM users WHERE email = ? AND is_deleted = 0", (email,)
        ).fetchone()

        if user is None or not check_password_hash(
            user["password_hash"], password
        ):
            error = "The email or password is incorrect. Please try again."
        else:
            session.clear()
            session["user_id"] = user["id"]
            return redirect(
                _safe_next(request.args.get("next")) or home_for(user)
            )

    return render_template(
        "auth/login.html",
        error=error,
        email=email,
    ), (401 if error else 200)


@bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


@bp.route("/register", methods=("GET", "POST"))
def register():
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
            "SELECT id FROM users WHERE email = ?",
            (form["email"],),
        ).fetchone()

        if existing_user is not None:
            errors["email"] = (
                "An account with this email address already exists."
            )

    if errors:
        return _render_register(form, errors)

    try:
        cursor = db.execute(
            "INSERT INTO users (role, first_name, last_name, email, password_hash) "
            "VALUES (?, ?, ?, ?, ?) RETURNING id",
            (
                "client",
                form["first_name"],
                form["last_name"],
                form["email"],
                generate_password_hash(password),
            ),
        )
        user_id = cursor.fetchone()["id"]
        db.commit()

    except (sqlite3.IntegrityError, psycopg.IntegrityError):
        db.rollback()
        errors["email"] = (
            "An account with this email address already exists."
        )
        return _render_register(form, errors)

    session.clear()
    session["user_id"] = user_id

    flash("Your account has been created. Welcome to LOANLY!", "success")
    return redirect(url_for("client.dashboard"))


@bp.route("/forgot-password", methods=("GET", "POST"))
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()

        user = get_db().execute(
            "SELECT id, email FROM users WHERE email = ?",
            (email,),
        ).fetchone()

        message = (
            "If an account with that email exists, "
            "a password reset link has been prepared."
        )

        if user is not None and current_app.debug:
            token = _generate_reset_token(user["email"])
            reset_url = url_for(
                "auth.reset_password",
                token=token,
                _external=True,
            )
            current_app.logger.info("Password reset link: %s", reset_url)

        return render_template(
            "auth/forgot_password.html",
            sent=True,
            message=message,
        )

    return render_template("auth/forgot_password.html", sent=False)


@bp.route("/reset-password/<token>", methods=("GET", "POST"))
def reset_password(token):
    email = _verify_reset_token(token)

    if email is None:
        return render_template(
            "auth/forgot_password.html",
            sent=False,
            error="This password reset link is invalid or has expired.",
        ), 400

    user = get_db().execute(
        "SELECT id FROM users WHERE email = ?",
        (email,),
    ).fetchone()

    if user is None:
        return render_template(
            "auth/forgot_password.html",
            sent=False,
            error="This password reset link is invalid or has expired.",
        ), 400

    error = None

    if request.method == "POST":
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if len(password) < 8:
            error = "Your password must be at least 8 characters long."
        elif password != confirm_password:
            error = "Passwords do not match."
        else:
            db = get_db()
            db.execute(
                "UPDATE users SET password_hash = ? WHERE id = ?",
                (generate_password_hash(password), user["id"]),
            )
            db.commit()

            flash("Your password has been reset. Please log in.", "success")
            return redirect(url_for("auth.login"))

    return render_template(
        "auth/reset_password.html",
        error=error,
    )
