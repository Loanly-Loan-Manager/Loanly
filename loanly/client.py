"""Block 3 – Client pages: dashboard, my loans, income & expenses.

Every route is already protected with @client_required, so `g.user` is the logged-in client.
Reference: the old client-side logic is in frontend/js/store.js in the git history (PR #24).
"""
import math
from datetime import date, datetime

from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for

from .db import get_db
from .decorators import client_required, csrf_token, login_required, validate_csrf_token
from .finance import EXPENSE_CATEGORIES, INCOME_CATEGORIES, LOAN_STATUSES

bp = Blueprint("client", __name__)
DELETE_CONFIRMATION_PHRASE = "Yes i want to delete my account"


@bp.route("/profile")
@login_required
def profile():
    """Show the signed-in user's basic account details."""
    deletion_request = get_db().execute(
        "SELECT * FROM account_deletion_requests WHERE user_id = ?"
        " AND status IN ('Pending', 'Rejected') ORDER BY id DESC LIMIT 1",
        (g.user["id"],),
    ).fetchone()
    return render_template(
        "client/profile.html",
        deletion_request=deletion_request,
        csrf_token=csrf_token(),
    )


@bp.route("/profile/delete", methods=("POST",))
@client_required
def delete_account():
    """Delete an unencumbered account or request admin approval for open records."""
    validate_csrf_token()
    confirmation = request.form.get("confirmation_phrase", "")
    if confirmation != DELETE_CONFIRMATION_PHRASE:
        flash("Enter the confirmation phrase exactly as shown to delete your account.", "danger")
        return redirect(url_for("client.profile"))

    db = get_db()
    user_id = g.user["id"]
    db.execute("BEGIN IMMEDIATE")
    pending_request = db.execute(
        "SELECT id FROM account_deletion_requests WHERE user_id = ? AND status = 'Pending'",
        (user_id,),
    ).fetchone()
    if pending_request:
        db.rollback()
        flash("Your account deletion request is already awaiting admin review.", "warning")
        return redirect(url_for("client.profile"))

    blockers = db.execute(
        "SELECT EXISTS (SELECT 1 FROM loans WHERE user_id = ? AND status IN ('Active', 'Approved'))"
        " AS has_open_loan,"
        " EXISTS (SELECT 1 FROM applications WHERE user_id = ? AND status = 'Pending')"
        " AS has_pending_application",
        (user_id, user_id),
    ).fetchone()
    if blockers["has_open_loan"] or blockers["has_pending_application"]:
        db.execute(
            "INSERT INTO account_deletion_requests (user_id, created_at) VALUES (?, ?)",
            (user_id, datetime.now().replace(microsecond=0).isoformat()),
        )
        db.commit()
        flash(
            "Your account has open loans or a pending application. "
            "An admin must review your deletion request.",
            "info",
        )
        return redirect(url_for("client.profile"))

    db.execute("DELETE FROM users WHERE id = ?", (user_id,))
    db.commit()
    session.clear()
    flash("Your account and associated records have been deleted.", "success")
    return redirect(url_for("auth.login"))


def _month_bounds():
    today = date.today()
    year = today.year + 1 if today.month == 12 else today.year
    next_month = date(year, today.month % 12 + 1, 1)
    return today.replace(day=1).isoformat(), next_month.isoformat()


def _monthly_totals(db, user_id, start, end):
    return db.execute(
        "SELECT COALESCE(SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END), 0) AS income,"
        " COALESCE(SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END), 0) AS expenses"
        " FROM transactions WHERE user_id = ? AND date >= ? AND date < ?",
        (user_id, start, end),
    ).fetchone()


def _client_loans(db, user_id):
    return db.execute(
        "SELECT lender, amount, rate, term_months, balance, status, id, NULL AS submitted_at"
        " FROM loans WHERE user_id = ?"
        " UNION ALL"
        " SELECT 'LOANLY', a.amount, a.rate, a.term_months, NULL, a.status, a.id, a.submitted_at"
        " FROM applications a WHERE a.user_id = ?"
        " AND NOT EXISTS (SELECT 1 FROM loans l WHERE l.application_id = a.id)"
        " ORDER BY submitted_at DESC, id DESC",
        (user_id, user_id),
    ).fetchall()


def _finance_context(db, user_id):
    start, end = _month_bounds()
    totals = _monthly_totals(db, user_id, start, end)
    transactions = db.execute(
        "SELECT * FROM transactions WHERE user_id = ? ORDER BY date DESC, id DESC",
        (user_id,),
    ).fetchall()
    category_totals = db.execute(
        "SELECT category, SUM(amount) AS amount FROM transactions"
        " WHERE user_id = ? AND type = 'expense' AND date >= ? AND date < ?"
        " GROUP BY category ORDER BY amount DESC, category",
        (user_id, start, end),
    ).fetchall()
    return {
        "totals": totals,
        "cash_flow": totals["income"] - totals["expenses"],
        "top_category": category_totals[0] if category_totals else None,
        "transactions": transactions,
        "categories_by_type": {
            "income": INCOME_CATEGORIES,
            "expense": EXPENSE_CATEGORIES,
        },
    }


@bp.route("/dashboard")
@client_required
def dashboard():
    db = get_db()
    user_id = g.user["id"]
    start, end = _month_bounds()
    totals = _monthly_totals(db, user_id, start, end)
    active = db.execute(
        "SELECT COUNT(*) AS count, COALESCE(SUM(balance), 0) AS debt"
        " FROM loans WHERE user_id = ? AND status = 'Active'",
        (user_id,),
    ).fetchone()
    loans = [loan for loan in _client_loans(db, user_id)
             if loan["status"] in ("Active", "Approved", "Pending")][:5]
    spending = db.execute(
        "SELECT category, SUM(amount) AS amount FROM transactions"
        " WHERE user_id = ? AND type = 'expense' AND date >= ? AND date < ?"
        " GROUP BY category ORDER BY amount DESC, category",
        (user_id, start, end),
    ).fetchall()
    total_expenses = totals["expenses"]
    spending = [
        {
            "category": row["category"],
            "amount": row["amount"],
            "percentage": row["amount"] * 100 / total_expenses if total_expenses else 0,
        }
        for row in spending
    ]
    return render_template(
        "client/dashboard.html",
        totals=totals,
        active=active,
        balance=totals["income"] - total_expenses,
        loans=loans,
        spending=spending,
    )


@bp.route("/loans")
@client_required
def loans():
    """List the user's loans and applications, optionally filtered by status."""
    status = request.args.get("status", "All")
    if status not in LOAN_STATUSES:
        status = "All"
    rows = _client_loans(get_db(), g.user["id"])
    if status != "All":
        rows = [row for row in rows if row["status"] == status]
    return render_template("client/loans.html", loans=rows, status=status)


@bp.route("/finances", methods=("GET", "POST"))
@client_required
def finances():
    """Show monthly totals and records, and save validated income or expense records."""
    db = get_db()
    user_id = g.user["id"]
    form = {}
    if request.method == "POST":
        form = {
            "type": request.form.get("type", ""),
            "description": request.form.get("description", "").strip(),
            "category": request.form.get("category", ""),
            "amount": request.form.get("amount", "").strip(),
            "date": request.form.get("date", "").strip(),
        }
        errors = []
        categories = {
            "income": INCOME_CATEGORIES,
            "expense": EXPENSE_CATEGORIES,
        }
        if form["type"] not in categories:
            errors.append("Choose income or expense.")
        if not form["description"]:
            errors.append("Enter a description.")
        if form["type"] in categories and form["category"] not in categories[form["type"]]:
            errors.append("Choose a valid category for this record type.")

        try:
            amount = float(form["amount"])
            if not math.isfinite(amount) or amount <= 0:
                raise ValueError
        except ValueError:
            errors.append("Enter an amount greater than zero.")
            amount = 0

        try:
            parsed_date = date.fromisoformat(form["date"])
            if parsed_date.isoformat() != form["date"]:
                raise ValueError
        except ValueError:
            errors.append("Enter a valid date.")

        if errors:
            context = _finance_context(db, user_id)
            context.update({"form": form, "errors": errors})
            return render_template(
                "client/finances.html",
                **context,
            ), 400

        db.execute(
            "INSERT INTO transactions (user_id, type, description, category, amount, date)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, form["type"], form["description"], form["category"], amount, form["date"]),
        )
        db.commit()
        flash("Record saved.", "success")
        return redirect(url_for("client.finances"))

    context = _finance_context(db, user_id)
    context.update({"form": form, "errors": []})
    return render_template(
        "client/finances.html",
        **context,
    )
