from urllib.parse import parse_qs, urlparse

import pytest
from werkzeug.security import generate_password_hash


def _csrf_token(client):
    with client.session_transaction() as session:
        return session["application_csrf_token"]


def _valid_application(**overrides):
    data = {
        "amount": "12000.00",
        "term_months": "24",
        "purpose": "Home improvement",
        "employment_status": "Employed full time",
        "employer": "Acme",
        "monthly_income": "4800",
        "existing_debt": "1500",
        "monthly_expenses": "2200",
        "confirm_info": "on",
    }
    data.update(overrides)
    return data


def _insert_application(db, user_id, **overrides):
    values = {
        "amount": 1000,
        "term_months": 12,
        "purpose": "Education",
        "rate": 12,
        "employment_status": "Student",
        "employer": "",
        "monthly_income": 2000,
        "existing_debt": 0,
        "monthly_expenses": 500,
        "status": "Pending",
        "note": "",
        "submitted_at": "2026-12-01T10:00:00",
    }
    values.update(overrides)
    cursor = db.execute(
        "INSERT INTO applications"
        " (user_id, amount, term_months, purpose, rate, employment_status, employer,"
        " monthly_income, existing_debt, monthly_expenses, status, note, submitted_at)"
        " VALUES (:user_id, :amount, :term_months, :purpose, :rate, :employment_status,"
        " :employer, :monthly_income, :existing_debt, :monthly_expenses, :status, :note,"
        " :submitted_at)",
        {"user_id": user_id, **values},
    )
    db.commit()
    return cursor.lastrowid


def test_apply_prefills_user_financial_data_and_renders_csrf_token(client, login_client, db):
    login_client()
    user = db.execute(
        "SELECT id, monthly_income FROM users WHERE email = ?",
        ("alex.johnson@example.com",),
    ).fetchone()

    response = client.get("/apply")

    assert response.status_code == 200
    assert b'name="csrf_token"' in response.data
    assert f'value="{user["monthly_income"]}"'.encode() in response.data
    assert len(_csrf_token(client)) >= 32


def test_apply_rejects_invalid_values_without_saving_a_draft(client, login_client, db):
    login_client()
    user_id = db.execute(
        "SELECT id FROM users WHERE email = ?", ("alex.johnson@example.com",)
    ).fetchone()["id"]
    before = db.execute(
        "SELECT COUNT(*) FROM applications WHERE user_id = ?", (user_id,)
    ).fetchone()[0]
    client.get("/apply")
    data = _valid_application()
    data["csrf_token"] = _csrf_token(client)
    response = client.post(
        "/apply",
        data={**data, "amount": "NaN", "purpose": "Unknown"},
    )

    assert response.status_code == 200
    assert b"Enter a valid amount" in response.data
    assert b"Choose a valid loan purpose" in response.data
    after = db.execute(
        "SELECT COUNT(*) FROM applications WHERE user_id = ?", (user_id,)
    ).fetchone()[0]
    assert after == before
    with client.session_transaction() as session:
        assert "application_draft" not in session


def test_apply_and_review_submit_a_pending_application(client, login_client, db):
    login_client()
    client.get("/apply")
    response = client.post(
        "/apply",
        data={**_valid_application(), "csrf_token": _csrf_token(client)},
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/apply/review")
    review = client.get("/apply/review")
    assert review.status_code == 200
    assert b"$12,000.00" in review.data
    assert b"Home improvement" in review.data

    response = client.post(
        "/apply/review",
        data={"csrf_token": _csrf_token(client)},
    )

    assert response.status_code == 302
    assert response.headers["Location"].startswith("/application?id=")
    application_id = int(parse_qs(urlparse(response.headers["Location"]).query)["id"][0])
    application = db.execute(
        "SELECT * FROM applications WHERE id = ?", (application_id,)
    ).fetchone()
    assert application["user_id"] == db.execute(
        "SELECT id FROM users WHERE email = ?", ("alex.johnson@example.com",)
    ).fetchone()["id"]
    assert application["amount"] == 12000
    assert application["term_months"] == 24
    assert application["rate"] == 12
    assert application["status"] == "Pending"
    assert application["monthly_expenses"] == 2200
    with client.session_transaction() as session:
        assert "application_draft" not in session

    status = client.get(response.headers["Location"])
    assert status.status_code == 200
    assert b"Application received" in status.data
    assert b"Pending" in status.data


def test_review_requires_a_draft_and_post_requires_csrf(client, login_client):
    login_client()
    response = client.get("/apply/review")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/apply")

    client.get("/apply")
    response = client.post(
        "/apply",
        data={**_valid_application(), "csrf_token": _csrf_token(client)},
    )
    assert response.status_code == 302
    response = client.post("/apply/review", data={})
    assert response.status_code == 400


def test_application_status_shows_empty_state_for_new_client(client, db):
    db.execute(
        "INSERT INTO users (role, first_name, last_name, email, password_hash)"
        " VALUES ('client', 'New', 'Applicant', 'new.applicant@example.com', ?)",
        (generate_password_hash("test-password"),),
    )
    db.commit()
    client.post(
        "/login",
        data={"email": "new.applicant@example.com", "password": "test-password"},
    )
    response = client.get("/application")
    assert response.status_code == 200
    assert b"No application yet" in response.data


@pytest.mark.parametrize(
    ("decision", "expected_status"),
    (("approved", "Approved"), ("rejected", "Rejected")),
)
def test_application_status_is_private_and_shows_admin_decision(
    client, login_client, login_admin, db, decision, expected_status
):
    applicant_id = db.execute(
        "SELECT id FROM users WHERE email = ?", ("alex.johnson@example.com",)
    ).fetchone()["id"]
    other_user_id = db.execute(
        "SELECT id FROM users WHERE email = ?", ("morgan.lee@example.com",)
    ).fetchone()["id"]
    other_application_id = _insert_application(db, other_user_id)

    login_client()
    assert client.get("/application").status_code == 200
    assert client.get(f"/application?id={other_application_id}").status_code == 404

    application_id = _insert_application(db, applicant_id)
    client.get("/logout")
    login_admin()
    response = client.post(
        f"/admin/applications/{application_id}",
        data={"decision": decision, "note": f"{expected_status} after review."},
    )
    assert response.status_code == 302

    loan = db.execute(
        "SELECT * FROM loans WHERE application_id = ?", (application_id,)
    ).fetchone()
    if expected_status == "Approved":
        assert loan is not None
        assert loan["status"] == "Approved"
    else:
        assert loan is None

    client.get("/logout")
    login_client()
    response = client.get(f"/application?id={application_id}")
    assert response.status_code == 200
    assert expected_status.encode() in response.data
    assert f"{expected_status} after review.".encode() in response.data


def test_application_status_rejects_malformed_id(client, login_client):
    login_client()
    assert client.get("/application?id=not-an-id").status_code == 404
