"""Block 3 – Client pages: dashboard, my loans, income & expenses.

Every route is already protected with @client_required, so `g.user` is the logged-in client.
The templates still show the demo HTML: replace the fixed values with data from SQLite.
Reference: the old client-side logic is in frontend/js/store.js in the git history (PR #24).
"""
from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from .db import get_db
from .decorators import client_required

bp = Blueprint("client", __name__)


@bp.route("/dashboard")
@client_required
def dashboard():
    """TODO (block 3): total active debt, this month's income, expenses and balance,
    the user's loans (Active / Approved / Pending) and expenses grouped by category."""
    return render_template("client/dashboard.html")


@bp.route("/loans")
@client_required
def loans():
    """TODO (block 3): list the user's loans and LOANLY applications.
    Filter with ?status=Active|Approved|Pending|Rejected (the pills on the page)."""
    return render_template("client/loans.html")


@bp.route("/finances", methods=("GET", "POST"))
@client_required
def finances():
    """TODO (block 3): this month's totals and the user's transactions.
    On POST validate type, description, category, amount > 0 and date,
    then INSERT INTO transactions and redirect back here."""
    if request.method == "POST":
        flash("Saving records is not connected yet (block 3).", "warning")
        return redirect(url_for("client.finances"))
    return render_template("client/finances.html")
