"""Block 5 – Admin portal: overview + queue, application review, borrowers.

Every route is protected with @admin_required, so only admins get here.
"""
import secrets
from datetime import date, datetime

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from werkzeug.security import generate_password_hash

from .db import get_db
from .decorators import admin_required, csrf_token, validate_csrf_token
from .finance import APPLICATION_STATUSES, quote

bp = Blueprint("admin", __name__, url_prefix="/admin")

BORROWER_STATUSES = ("Up to date", "Payment late", "Pending application")


@bp.route("/deletion-requests")
@admin_required
def deletion_requests():
    rows = get_db().execute(
        "SELECT r.id, r.created_at, u.first_name, u.last_name, u.email,"
        " (SELECT COUNT(*) FROM loans l WHERE l.user_id = u.id"
        "  AND l.status IN ('Active', 'Approved')) AS open_loan_count,"
        " (SELECT COUNT(*) FROM applications a WHERE a.user_id = u.id"
        "  AND a.status = 'Pending') AS pending_application_count"
        " FROM account_deletion_requests r"
        " JOIN users u ON u.id = r.user_id"
        " WHERE r.status = 'Pending' ORDER BY r.created_at, r.id"
    ).fetchall()
    return render_template(
        "admin/deletion_requests.html",
        requests=rows,
        csrf_token=csrf_token(),
    )


@bp.route("/deletion-requests/<int:request_id>", methods=("POST",))
@admin_required
def review_deletion_request(request_id):
    validate_csrf_token()
    db = get_db()
    db.execute("BEGIN IMMEDIATE")
    deletion_request = db.execute(
        "SELECT id, user_id FROM account_deletion_requests"
        " WHERE id = ? AND status = 'Pending'",
        (request_id,),
    ).fetchone()
    if deletion_request is None:
        abort(404)

    decision = request.form.get("decision")
    if decision not in ("approve", "reject"):
        db.rollback()
        flash("Choose whether to approve or reject this request.", "danger")
        return redirect(url_for("admin.deletion_requests"))

    reviewed_at = datetime.now().replace(microsecond=0).isoformat()
    note = request.form.get("note", "").strip()
    if len(note) > 500:
        db.rollback()
        flash("The admin note must be 500 characters or fewer.", "danger")
        return redirect(url_for("admin.deletion_requests"))
    if decision == "approve":
        user_id = deletion_request["user_id"]
        anonymized_email = f"deleted-{user_id}-{secrets.token_hex(8)}@accounts.invalid"
        db.execute(
            "UPDATE users SET first_name = 'Deleted', last_name = 'User', email = ?,"
            " password_hash = ?, employment_status = '', employer = '', monthly_income = 0,"
            " is_deleted = 1 WHERE id = ?",
            (anonymized_email, generate_password_hash(secrets.token_urlsafe(32)), user_id),
        )
        db.execute(
            "UPDATE applications SET employment_status = '', employer = '' WHERE user_id = ?",
            (user_id,),
        )
        db.execute(
            "UPDATE applications SET status = 'Rejected',"
            " note = 'Closed because account deletion was approved.',"
            " decided_at = ?, decided_by = ?"
            " WHERE user_id = ? AND status = 'Pending'",
            (reviewed_at, g.user["id"], user_id),
        )
        status = "Approved"
    else:
        status = "Rejected"

    db.execute(
        "UPDATE account_deletion_requests SET status = ?, reviewed_at = ?, reviewed_by = ?,"
        " admin_note = ? WHERE id = ?",
        (status, reviewed_at, g.user["id"], note, request_id),
    )
    db.commit()
    if decision == "approve":
        flash("Deletion approved. The account was anonymized and financial history retained.", "success")
    else:
        flash("Deletion request rejected. The user can review the decision on their profile.", "info")
    return redirect(url_for("admin.deletion_requests"))


@bp.route("/")
@admin_required
def overview():
    db = get_db()
    month_start = date.today().replace(day=1).isoformat()

    stats = db.execute(
        "SELECT COUNT(*) AS total,"
        " SUM(CASE WHEN submitted_at >= ? THEN 1 ELSE 0 END) AS this_month,"
        " SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) AS pending,"
        " MIN(CASE WHEN status = 'Pending' THEN submitted_at END) AS oldest_pending,"
        " SUM(CASE WHEN status = 'Approved' THEN 1 ELSE 0 END) AS approved,"
        " COALESCE(SUM(CASE WHEN status = 'Approved' THEN amount END), 0) AS approved_volume"
        " FROM applications",
        (month_start,),
    ).fetchone()
    borrowers = db.execute(
        "SELECT COUNT(DISTINCT l.user_id) AS count FROM loans l JOIN users u ON u.id = l.user_id"
        " WHERE l.status = 'Active' AND u.is_deleted = 0"
    ).fetchone()["count"]
    new_clients = db.execute(
        "SELECT COUNT(*) AS count FROM users WHERE role = 'client' AND is_deleted = 0"
        " AND customer_since >= ?", (month_start,)
    ).fetchone()["count"]

    oldest_days = None
    if stats["oldest_pending"]:
        oldest_days = (datetime.now() - datetime.fromisoformat(stats["oldest_pending"])).days

    # Queue, filtered with ?q=<name or id>&status=<status>
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "All")
    sql = (
        "SELECT a.*, u.first_name, u.last_name FROM applications a"
        " JOIN users u ON u.id = a.user_id WHERE 1 = 1"
    )
    params = []
    if q:
        sql += " AND (u.first_name || ' ' || u.last_name LIKE ? OR CAST(a.id AS TEXT) LIKE ?)"
        params += [f"%{q}%", f"%{q.upper().lstrip('#').removeprefix('LN-')}%"]
    if status in APPLICATION_STATUSES:
        sql += " AND a.status = ?"
        params.append(status)
    sql += " ORDER BY a.submitted_at DESC"
    queue = db.execute(sql, params).fetchall()

    return render_template(
        "admin/overview.html",
        stats=stats,
        oldest_days=oldest_days,
        borrowers=borrowers,
        new_clients=new_clients,
        queue=queue,
        q=q,
        status=status,
    )


@bp.route("/applications/<int:app_id>", methods=("GET", "POST"))
@admin_required
def application_detail(app_id):
    db = get_db()
    app = db.execute(
        "SELECT a.*, u.first_name, u.last_name, u.email, u.customer_since FROM applications a"
        " JOIN users u ON u.id = a.user_id WHERE a.id = ?",
        (app_id,),
    ).fetchone()
    if app is None:
        abort(404)

    if request.method == "POST":
        decision = request.form.get("decision")
        note = request.form.get("note", "").strip()
        if app["status"] != "Pending":
            flash("This application was already decided.", "warning")
        elif decision not in ("approved", "rejected"):
            flash("Choose Approve or Reject.", "danger")
        else:
            db.execute(
                "UPDATE applications SET status = ?, note = ?, decided_at = ?, decided_by = ? WHERE id = ?",
                (decision.capitalize(), note, datetime.now().replace(microsecond=0).isoformat(),
                 g.user["id"], app_id),
            )
            if decision == "approved":
                db.execute(
                    "INSERT INTO loans (user_id, lender, amount, rate, term_months, balance, status, application_id)"
                    " VALUES (?, 'LOANLY', ?, ?, ?, ?, 'Approved', ?)",
                    (app["user_id"], app["amount"], app["rate"], app["term_months"], app["amount"], app_id),
                )
            db.commit()
            flash("Decision saved. The client's application status is updated.", "success")
        return redirect(url_for("admin.application_detail", app_id=app_id))

    loans = db.execute(
        "SELECT * FROM loans WHERE user_id = ? AND status = 'Active' ORDER BY balance DESC",
        (app["user_id"],),
    ).fetchall()
    dti = app["existing_debt"] / app["monthly_income"] if app["monthly_income"] else None
    return render_template(
        "admin/application.html",
        app=app,
        loans=loans,
        estimate=quote(app["amount"], app["term_months"], app["rate"]),
        dti=dti,
    )


@bp.route("/borrowers")
@admin_required
def borrowers():
    rows = get_db().execute(
        "SELECT u.*,"
        " (SELECT COUNT(*) FROM loans l WHERE l.user_id = u.id AND l.status = 'Active') AS loan_count,"
        " (SELECT COALESCE(SUM(balance), 0) FROM loans l WHERE l.user_id = u.id AND l.status = 'Active') AS total_debt,"
        " (SELECT MAX(id) FROM applications a WHERE a.user_id = u.id) AS latest_app,"
        " EXISTS (SELECT 1 FROM applications a WHERE a.user_id = u.id AND a.status = 'Pending') AS has_pending"
        " FROM users u WHERE u.role = 'client' AND u.is_deleted = 0"
        " ORDER BY u.last_name, u.first_name"
    ).fetchall()

    people = []
    for row in rows:
        person = dict(row)
        if row["payment_status"] == "late":
            person["status"] = "Payment late"
        elif row["has_pending"]:
            person["status"] = "Pending application"
        else:
            person["status"] = "Up to date"
        people.append(person)

    active_count = sum(1 for p in people if p["loan_count"] > 0)
    total = len(people)

    # Filter with ?q=<name or email>&status=<status>
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "All")
    if q:
        needle = q.lower()
        people = [p for p in people
                  if needle in f"{p['first_name']} {p['last_name']}".lower() or needle in p["email"].lower()]
    if status in BORROWER_STATUSES:
        people = [p for p in people if p["status"] == status]

    return render_template(
        "admin/borrowers.html",
        people=people,
        active_count=active_count,
        total=total,
        q=q,
        status=status,
        statuses=BORROWER_STATUSES,
    )
