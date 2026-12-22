from datetime import date

import pytest


def test_profile_requires_login(client):
    response = client.get("/profile")

    assert response.status_code == 302
    assert response.headers["Location"].startswith("/login")


def test_profile_shows_signed_in_users_account_details(client, login_client):
    login_client()

    response = client.get("/profile")

    assert response.status_code == 200
    assert b"Alex Johnson" in response.data
    assert b"alex.johnson@example.com" in response.data
    assert b"Client" in response.data
    assert b'href="/profile"' in response.data
    assert b'data-bs-target="#deleteAccountModal"' in response.data
    assert b"Yes i want to delete my account" in response.data
    assert b"password_hash" not in response.data


def test_admin_can_view_their_profile(client, login_admin):
    login_admin()

    response = client.get("/profile")

    assert response.status_code == 200
    assert b"Morgan Lee" in response.data
    assert b"morgan.lee@example.com" in response.data
    assert b"Admin" in response.data


def test_dashboard_shows_current_user_financial_totals(client, login_client):
    login_client()

    response = client.get("/dashboard")

    assert response.status_code == 200
    assert b"Hi, Alex" in response.data
    assert b"$10,150" in response.data
    assert b"$4,800" in response.data
    assert b"$3,170" in response.data
    assert b"$1,630" in response.data
    assert b"Housing" in response.data


def test_loans_filter_by_status_and_only_show_current_users_loans(client, db, login_client):
    taylor_id = db.execute(
        "SELECT id FROM users WHERE email = ?", ("taylor.kim@example.com",)
    ).fetchone()["id"]
    db.execute(
        "INSERT INTO loans (user_id, lender, amount, rate, term_months, balance, status)"
        " VALUES (?, 'Private Taylor Loan', 1234, 5, 12, 1000, 'Active')",
        (taylor_id,),
    )
    db.commit()
    login_client()

    response = client.get("/loans?status=Pending")

    assert response.status_code == 200
    assert b"LOANLY" in response.data
    assert b"Northwind Bank" not in response.data
    assert b"Private Taylor Loan" not in response.data


def test_finance_record_is_saved_for_logged_in_user(client, db, login_client):
    login_client()
    today = date.today().isoformat()

    response = client.post(
        "/finances",
        data={
            "type": "expense",
            "description": "New groceries",
            "category": "Food",
            "amount": "42.50",
            "date": today,
        },
    )

    assert response.status_code == 302
    record = db.execute(
        "SELECT t.*, u.email FROM transactions t JOIN users u ON u.id = t.user_id"
        " WHERE t.description = ?",
        ("New groceries",),
    ).fetchone()
    assert record["email"] == "alex.johnson@example.com"
    assert record["type"] == "expense"
    assert record["amount"] == pytest.approx(42.50)


@pytest.mark.parametrize(
    "overrides",
    [
        {"type": "transfer"},
        {"category": "Housing"},
        {"description": " "},
        {"amount": "0"},
        {"amount": "inf"},
        {"date": "not-a-date"},
    ],
)
def test_finances_rejects_invalid_records(client, db, login_client, overrides):
    login_client()
    data = {
        "type": "income",
        "description": "Side job",
        "category": "Freelance",
        "amount": "250",
        "date": date.today().isoformat(),
    }
    data.update(overrides)
    before = db.execute(
        "SELECT COUNT(*) FROM transactions WHERE user_id ="
        " (SELECT id FROM users WHERE email = 'alex.johnson@example.com')"
    ).fetchone()[0]

    response = client.post("/finances", data=data)

    after = db.execute(
        "SELECT COUNT(*) FROM transactions WHERE user_id ="
        " (SELECT id FROM users WHERE email = 'alex.johnson@example.com')"
    ).fetchone()[0]
    assert response.status_code == 400
    assert b"alert-danger" in response.data
    assert after == before


def test_finances_does_not_show_another_users_records(client, db, login_client):
    taylor_id = db.execute(
        "SELECT id FROM users WHERE email = ?", ("taylor.kim@example.com",)
    ).fetchone()["id"]
    db.execute(
        "INSERT INTO transactions (user_id, type, description, category, amount, date)"
        " VALUES (?, 'income', 'Taylor private record', 'Salary', 999, ?)",
        (taylor_id, date.today().isoformat()),
    )
    db.commit()
    login_client()

    response = client.get("/finances")

    assert response.status_code == 200
    assert b"Taylor private record" not in response.data
