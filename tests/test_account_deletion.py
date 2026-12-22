import re
import sqlite3
from datetime import date

from loanly import create_app
from loanly.db import get_db


def _csrf_token(response):
    match = re.search(rb'name="csrf_token" value="([^"]+)"', response.data)
    assert match is not None
    return match.group(1).decode()


def _request_deletion(
    client,
    confirmation_phrase="Yes i want to delete my account",
    token=None,
):
    if token is None:
        token = _csrf_token(client.get("/profile"))
    return client.post(
        "/profile/delete",
        data={"confirmation_phrase": confirmation_phrase, "csrf_token": token},
    )


def _create_account(client, db):
    response = client.post(
        "/register",
        data={
            "first_name": "Ada",
            "last_name": "Lovelace",
            "email": "ada.lovelace@example.com",
            "password": "correct-horse-123",
            "confirm_password": "correct-horse-123",
            "terms": "on",
        },
    )
    assert response.status_code == 302
    return db.execute(
        "SELECT id FROM users WHERE email = ?", ("ada.lovelace@example.com",)
    ).fetchone()["id"]


def test_wrong_confirmation_phrase_does_not_create_deletion_request(client, db, login_client):
    login_client()

    response = _request_deletion(client, "Alex Wrong")

    assert response.status_code == 302
    assert db.execute(
        "SELECT id FROM users WHERE email = ?", ("alex.johnson@example.com",)
    ).fetchone() is not None
    assert db.execute("SELECT COUNT(*) FROM account_deletion_requests").fetchone()[0] == 0


def test_account_deletion_requires_csrf_token(client, db, login_client):
    login_client()

    response = client.post(
        "/profile/delete",
        data={"confirmation_phrase": "Yes i want to delete my account"},
    )

    assert response.status_code == 400
    assert db.execute(
        "SELECT id FROM users WHERE email = ?", ("alex.johnson@example.com",)
    ).fetchone() is not None


def test_unencumbered_user_deletion_removes_account_and_cascades_history(client, db):
    user_id = _create_account(client, db)
    db.execute(
        "INSERT INTO loans (user_id, lender, amount, rate, term_months, balance, status)"
        " VALUES (?, 'Old lender', 500, 5, 6, 0, 'Paid off')",
        (user_id,),
    )
    db.execute(
        "INSERT INTO transactions (user_id, type, description, category, amount, date)"
        " VALUES (?, 'income', 'Salary', 'Salary', 100, ?)",
        (user_id, date.today().isoformat()),
    )
    db.commit()

    response = _request_deletion(client)

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")
    assert db.execute("SELECT id FROM users WHERE id = ?", (user_id,)).fetchone() is None
    assert db.execute("SELECT COUNT(*) FROM loans WHERE user_id = ?", (user_id,)).fetchone()[0] == 0
    assert db.execute(
        "SELECT COUNT(*) FROM transactions WHERE user_id = ?", (user_id,)
    ).fetchone()[0] == 0
    assert client.get("/profile").headers["Location"].startswith("/login")


def test_open_loan_requires_admin_approval(client, db):
    user_id = _create_account(client, db)
    db.execute(
        "INSERT INTO loans (user_id, lender, amount, rate, term_months, balance, status)"
        " VALUES (?, 'LOANLY', 500, 5, 6, 500, 'Approved')",
        (user_id,),
    )
    db.commit()

    response = _request_deletion(client)

    assert response.status_code == 302
    user = db.execute("SELECT is_deleted FROM users WHERE id = ?", (user_id,)).fetchone()
    assert user["is_deleted"] == 0
    request_row = db.execute(
        "SELECT status FROM account_deletion_requests WHERE user_id = ?", (user_id,)
    ).fetchone()
    assert request_row["status"] == "Pending"


def test_non_admin_cannot_open_deletion_queue(client, login_client):
    login_client()

    response = client.get("/admin/deletion-requests")

    assert response.status_code == 302
    assert response.headers["Location"] == "/dashboard"


def test_pending_application_requires_admin_approval_and_prevents_duplicates(
    client, db, login_client
):
    login_client()

    token = _csrf_token(client.get("/profile"))
    response = _request_deletion(client, token=token)
    request_id = db.execute(
        "SELECT id FROM account_deletion_requests WHERE user_id ="
        " (SELECT id FROM users WHERE email = 'alex.johnson@example.com')"
    ).fetchone()["id"]
    duplicate = _request_deletion(client, token=token)

    assert response.status_code == 302
    assert duplicate.status_code == 302
    assert db.execute(
        "SELECT COUNT(*) FROM account_deletion_requests WHERE user_id ="
        " (SELECT id FROM users WHERE email = 'alex.johnson@example.com')"
    ).fetchone()[0] == 1
    assert b"waiting for admin review" in client.get("/profile").data
    assert db.execute(
        "SELECT status FROM account_deletion_requests WHERE id = ?", (request_id,)
    ).fetchone()["status"] == "Pending"


def test_admin_approval_anonymizes_user_and_preserves_financial_history(app, db):
    client = app.test_client()
    user_response = client.post(
        "/login",
        data={"email": "alex.johnson@example.com", "password": "loanly123"},
    )
    assert user_response.status_code == 302
    _request_deletion(client)
    user_id = db.execute(
        "SELECT id FROM users WHERE email = ?", ("alex.johnson@example.com",)
    ).fetchone()["id"]
    request_id = db.execute(
        "SELECT id FROM account_deletion_requests WHERE user_id = ?", (user_id,)
    ).fetchone()["id"]
    original_transaction_count = db.execute(
        "SELECT COUNT(*) FROM transactions WHERE user_id = ?", (user_id,)
    ).fetchone()[0]

    admin = app.test_client()
    assert admin.post(
        "/login",
        data={"email": "morgan.lee@example.com", "password": "loanly123"},
    ).status_code == 302
    queue = admin.get("/admin/deletion-requests")
    assert queue.status_code == 200
    assert b"Alex Johnson" in queue.data
    token = _csrf_token(queue)
    missing_token = admin.post(
        f"/admin/deletion-requests/{request_id}",
        data={"decision": "approve"},
    )
    assert missing_token.status_code == 400
    assert db.execute(
        "SELECT is_deleted FROM users WHERE id = ?", (user_id,)
    ).fetchone()["is_deleted"] == 0
    decision = admin.post(
        f"/admin/deletion-requests/{request_id}",
        data={"decision": "approve", "csrf_token": token},
    )

    user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    assert decision.status_code == 302
    assert user["is_deleted"] == 1
    assert user["first_name"] == "Deleted"
    assert user["last_name"] == "User"
    assert user["email"] != "alex.johnson@example.com"
    assert db.execute(
        "SELECT COUNT(*) FROM loans WHERE user_id = ?", (user_id,)
    ).fetchone()[0] > 0
    assert db.execute(
        "SELECT COUNT(*) FROM transactions WHERE user_id = ?", (user_id,)
    ).fetchone()[0] == original_transaction_count
    pending_application = db.execute(
        "SELECT status, note FROM applications WHERE user_id = ? AND id = 1042",
        (user_id,),
    ).fetchone()
    assert pending_application["status"] == "Rejected"
    assert "account deletion was approved" in pending_application["note"]
    assert db.execute(
        "SELECT status FROM account_deletion_requests WHERE id = ?", (request_id,)
    ).fetchone()["status"] == "Approved"
    assert client.get("/profile").headers["Location"].startswith("/login")
    assert client.post(
        "/login",
        data={"email": "alex.johnson@example.com", "password": "loanly123"},
    ).status_code == 401


def test_admin_rejection_keeps_account_and_shows_note_to_user(client, db, login_client, app):
    login_client()
    _request_deletion(client)
    request_id = db.execute(
        "SELECT id FROM account_deletion_requests ORDER BY id DESC LIMIT 1"
    ).fetchone()["id"]

    admin = app.test_client()
    admin.post("/login", data={"email": "morgan.lee@example.com", "password": "loanly123"})
    token = _csrf_token(admin.get("/admin/deletion-requests"))
    response = admin.post(
        f"/admin/deletion-requests/{request_id}",
        data={
            "decision": "reject",
            "note": "Please settle the outstanding loan first.",
            "csrf_token": token,
        },
    )

    assert response.status_code == 302
    assert db.execute(
        "SELECT is_deleted FROM users WHERE email = ?", ("alex.johnson@example.com",)
    ).fetchone()["is_deleted"] == 0
    assert b"not approved" in client.get("/profile").data
    assert b"Please settle the outstanding loan first." in client.get("/profile").data


def test_existing_database_is_migrated_without_resetting_users(tmp_path):
    database = tmp_path / "existing.sqlite"
    connection = sqlite3.connect(database)
    connection.executescript(
        """
        CREATE TABLE users (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          role TEXT NOT NULL,
          first_name TEXT NOT NULL,
          last_name TEXT NOT NULL,
          email TEXT NOT NULL,
          password_hash TEXT NOT NULL,
          employment_status TEXT NOT NULL DEFAULT '',
          employer TEXT NOT NULL DEFAULT '',
          monthly_income REAL NOT NULL DEFAULT 0,
          payment_status TEXT NOT NULL DEFAULT 'up_to_date',
          customer_since TEXT NOT NULL DEFAULT (date('now'))
        );
        INSERT INTO users (role, first_name, last_name, email, password_hash)
        VALUES ('client', 'Existing', 'User', 'existing@example.com', 'hash');
        """
    )
    connection.commit()
    connection.close()

    app = create_app(
        {
            "TESTING": True,
            "DATABASE": str(database),
            "DATABASE_URL": None,
            "SECRET_KEY": "test",
        }
    )
    with app.app_context():
        db = get_db()
        columns = {row["name"] for row in db.execute("PRAGMA table_info(users)")}
        user = db.execute(
            "SELECT email, is_deleted FROM users WHERE email = ?",
            ("existing@example.com",),
        ).fetchone()
        request_table = db.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
            " AND name = 'account_deletion_requests'"
        ).fetchone()

    assert "is_deleted" in columns
    assert user["email"] == "existing@example.com"
    assert user["is_deleted"] == 0
    assert request_table is not None
