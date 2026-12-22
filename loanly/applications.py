"""Client loan application form, review, submission, and status pages."""
import hmac
import math
import secrets
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for

from .db import get_db
from .decorators import client_required
from .finance import (
    ANNUAL_RATE,
    EMPLOYMENT_STATUSES,
    MAX_LOAN,
    MIN_LOAN,
    PURPOSES,
    TERMS,
    quote,
)

bp = Blueprint("applications", __name__)
_DRAFT_KEY = "application_draft"
_CSRF_KEY = "application_csrf_token"
_MONEY_FIELDS = ("monthly_income", "existing_debt", "monthly_expenses")


def _csrf_token():
    token = session.get(_CSRF_KEY)
    if token is None:
        token = secrets.token_urlsafe(32)
        session[_CSRF_KEY] = token
    return token


def _validate_csrf():
    expected = session.get(_CSRF_KEY)
    submitted = request.form.get("csrf_token", "")
    if not expected or not submitted or not hmac.compare_digest(expected, submitted):
        abort(400)


def _default_form():
    db = get_db()
    existing_debt = db.execute(
        "SELECT COALESCE(SUM(balance), 0) AS total FROM loans"
        " WHERE user_id = ? AND status IN ('Active', 'Approved')",
        (g.user["id"],),
    ).fetchone()["total"]
    month_start = date.today().replace(day=1).isoformat()
    monthly_expenses = db.execute(
        "SELECT COALESCE(SUM(amount), 0) AS total FROM transactions"
        " WHERE user_id = ? AND type = 'expense' AND date >= ?",
        (g.user["id"], month_start),
    ).fetchone()["total"]
    employment_status = g.user["employment_status"]
    if employment_status not in EMPLOYMENT_STATUSES:
        employment_status = ""
    return {
        "amount": "5000",
        "term_months": "12",
        "purpose": "",
        "employment_status": employment_status,
        "employer": g.user["employer"],
        "monthly_income": str(g.user["monthly_income"]),
        "existing_debt": str(existing_debt),
        "monthly_expenses": str(monthly_expenses),
        "confirm_info": False,
    }


def _request_form():
    return {
        "amount": request.form.get("amount", "").strip(),
        "term_months": request.form.get("term_months", "").strip(),
        "purpose": request.form.get("purpose", "").strip(),
        "employment_status": request.form.get("employment_status", "").strip(),
        "employer": request.form.get("employer", "").strip(),
        "monthly_income": request.form.get("monthly_income", "").strip(),
        "existing_debt": request.form.get("existing_debt", "").strip(),
        "monthly_expenses": request.form.get("monthly_expenses", "").strip(),
        "confirm_info": request.form.get("confirm_info") == "on",
    }


def _parse_money(value, field, errors, *, minimum=Decimal("0"), maximum=None):
    try:
        if not value or len(value) > 32:
            raise InvalidOperation
        amount = Decimal(value)
        if (
            not amount.is_finite()
            or amount.as_tuple().exponent < -2
            or not math.isfinite(float(amount))
        ):
            raise InvalidOperation
    except (InvalidOperation, OverflowError, ValueError):
        errors[field] = "Enter a valid amount with no more than two decimal places."
        return None

    if amount < minimum:
        errors[field] = f"Amount must be at least ${minimum:,.2f}."
    elif maximum is not None and amount > maximum:
        errors[field] = f"Amount must not exceed ${maximum:,.2f}."
    return amount


def _validate_form(form):
    errors = {}
    amount = _parse_money(
        form["amount"], "amount", errors,
        minimum=Decimal(str(MIN_LOAN)), maximum=Decimal(str(MAX_LOAN)),
    )
    money_values = {
        field: _parse_money(form[field], field, errors)
        for field in _MONEY_FIELDS
    }

    try:
        term_months = int(form["term_months"])
    except (TypeError, ValueError):
        term_months = None
    if term_months not in TERMS:
        errors["term_months"] = "Choose a repayment term from the list."

    if form["purpose"] not in PURPOSES:
        errors["purpose"] = "Choose a valid loan purpose."
    if form["employment_status"] not in EMPLOYMENT_STATUSES:
        errors["employment_status"] = "Choose a valid employment status."
    if len(form["employer"]) > 120:
        errors["employer"] = "Employer must be 120 characters or fewer."
    if not form["confirm_info"]:
        errors["confirm_info"] = "Confirm that your information is accurate."

    if errors:
        return errors, None

    return {}, {
        "amount": f"{amount:.2f}",
        "term_months": str(term_months),
        "purpose": form["purpose"],
        "employment_status": form["employment_status"],
        "employer": form["employer"],
        "monthly_income": f"{money_values['monthly_income']:.2f}",
        "existing_debt": f"{money_values['existing_debt']:.2f}",
        "monthly_expenses": f"{money_values['monthly_expenses']:.2f}",
        "confirm_info": True,
    }


def _render_apply(form, errors=None, status=200):
    try:
        amount = Decimal(form.get("amount") or "0")
        if (
            not amount.is_finite()
            or amount < 0
            or amount > MAX_LOAN
            or not math.isfinite(float(amount))
        ):
            amount = Decimal("0")
    except (InvalidOperation, OverflowError, ValueError):
        amount = Decimal("0")
    try:
        term_months = int(form.get("term_months") or 12)
    except (TypeError, ValueError):
        term_months = 12
    if term_months not in TERMS:
        term_months = 12
    return render_template(
        "applications/apply.html",
        form=form,
        errors=errors or {},
        csrf_token=_csrf_token(),
        estimate=quote(amount, term_months),
        annual_rate=ANNUAL_RATE,
        purposes=PURPOSES,
        employment_statuses=EMPLOYMENT_STATUSES,
        terms=TERMS,
        min_loan=MIN_LOAN,
        max_loan=MAX_LOAN,
    ), status


@bp.route("/apply", methods=("GET", "POST"))
@client_required
def apply():
    if request.method == "POST":
        _validate_csrf()
        form = _request_form()
        errors, draft = _validate_form(form)
        if errors:
            return _render_apply(form, errors)
        session[_DRAFT_KEY] = draft
        return redirect(url_for("applications.review"))

    form = _default_form()
    form.update(session.get(_DRAFT_KEY, {}))
    return _render_apply(form)


@bp.route("/apply/review", methods=("GET", "POST"))
@client_required
def review():
    draft = session.get(_DRAFT_KEY)
    if not draft:
        flash("Enter your application details before reviewing them.", "warning")
        return redirect(url_for("applications.apply"))

    if request.method == "POST":
        _validate_csrf()
        db = get_db()
        cursor = db.execute(
            "INSERT INTO applications"
            " (user_id, amount, term_months, purpose, rate, employment_status, employer,"
            " monthly_income, existing_debt, monthly_expenses, status, submitted_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending', ?) RETURNING id",
            (
                g.user["id"],
                float(draft["amount"]),
                int(draft["term_months"]),
                draft["purpose"],
                ANNUAL_RATE,
                draft["employment_status"],
                draft["employer"],
                float(draft["monthly_income"]),
                float(draft["existing_debt"]),
                float(draft["monthly_expenses"]),
                datetime.now().replace(microsecond=0).isoformat(),
            ),
        )
        application_id = cursor.fetchone()["id"]
        db.commit()
        session.pop(_DRAFT_KEY, None)
        flash("Your loan application has been submitted for review.", "success")
        return redirect(url_for("applications.status", id=application_id))

    return render_template(
        "applications/review.html",
        draft=draft,
        estimate=quote(draft["amount"], draft["term_months"]),
        csrf_token=_csrf_token(),
    )


@bp.route("/application")
@client_required
def status():
    db = get_db()
    application_id = request.args.get("id")
    if application_id is not None:
        try:
            application_id = int(application_id)
        except ValueError:
            abort(404)
        application = db.execute(
            "SELECT * FROM applications WHERE id = ? AND user_id = ?",
            (application_id, g.user["id"]),
        ).fetchone()
        if application is None:
            abort(404)
    else:
        application = db.execute(
            "SELECT * FROM applications WHERE user_id = ?"
            " ORDER BY submitted_at DESC, id DESC LIMIT 1",
            (g.user["id"],),
        ).fetchone()

    estimate = (
        quote(application["amount"], application["term_months"], application["rate"])
        if application is not None
        else None
    )
    return render_template(
        "applications/status.html",
        application=application,
        estimate=estimate,
    )
