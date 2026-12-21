"""Block 4 – Loan applications: form, review, submit and status page.

Flow:  apply (form)  ->  review (check the data)  ->  submit  ->  status (Pending timeline)
Tip: keep the form data between apply and review in `session["draft"]`.
Use finance.quote(amount, months) for the estimate and finance.TERMS / PURPOSES /
EMPLOYMENT_STATUSES / MIN_LOAN / MAX_LOAN to validate.
"""
from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for

from .db import get_db
from .decorators import client_required
from .finance import ANNUAL_RATE, quote

bp = Blueprint("applications", __name__)


@bp.route("/apply", methods=("GET", "POST"))
@client_required
def apply():
    """TODO (block 4): GET shows the form, pre-filled with the draft or the user's data.
    POST validates on the server, saves session["draft"] and redirects to review."""
    if request.method == "POST":
        flash("Applications are not connected yet (block 4).", "warning")
        return redirect(url_for("applications.apply"))
    return render_template("applications/apply.html")


@bp.route("/apply/review", methods=("GET", "POST"))
@client_required
def review():
    """TODO (block 4): GET shows the draft and the estimate.
    POST inserts the application (status 'Pending', rate ANNUAL_RATE), clears the draft
    and redirects to the status page with ?id=<new id>."""
    if request.method == "POST":
        flash("Applications are not connected yet (block 4).", "warning")
        return redirect(url_for("applications.review"))
    return render_template("applications/review.html")


@bp.route("/application")
@client_required
def status():
    """TODO (block 4): show ?id=<id> (only if it belongs to g.user) or the latest application.
    Show the empty state when the user has none."""
    return render_template("applications/status.html")
