"""Block 5 – Admin portal: overview + queue, application review, borrowers.

Every route is protected with @admin_required, so only admins get here.
"""
from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from .db import get_db
from .decorators import admin_required

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("/")
@admin_required
def overview():
    """TODO (block 5): stats calculated from the database (total requests, pending + oldest,
    approved volume, active borrowers) and the application queue.
    Filter with ?q=<name or id>&status=<Pending|Approved|Rejected>."""
    return render_template("admin/overview.html")


@bp.route("/applications/<int:app_id>", methods=("GET", "POST"))
@admin_required
def application_detail(app_id):
    """TODO (block 5): show the application, the applicant and their active loans.
    POST with decision=approved|rejected and note: only if the application is still Pending.
    Save status, note, decided_at, decided_by. If approved, INSERT a LOANLY loan
    (status 'Approved', application_id = app_id). Then flash "Decision saved." and redirect."""
    if request.method == "POST":
        flash("Decisions are not connected yet (block 5).", "warning")
        return redirect(url_for("admin.application_detail", app_id=app_id))
    return render_template("admin/application.html", app_id=app_id)


@bp.route("/borrowers")
@admin_required
def borrowers():
    """TODO (block 5): every client with number of active loans, total debt, monthly income,
    customer since and status (Up to date / Payment late / Pending application).
    Filter with ?q=<name or email>&status=<status>."""
    return render_template("admin/borrowers.html")
