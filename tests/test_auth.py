from werkzeug.security import check_password_hash


def test_passwords_are_stored_hashed(db):
    stored = db.execute(
        "SELECT password_hash FROM users WHERE email = 'alex.johnson@example.com'"
    ).fetchone()["password_hash"]
    assert stored != "loanly123"
    assert stored.startswith(("scrypt:", "pbkdf2:"))
    assert check_password_hash(stored, "loanly123")


def test_login_with_correct_password_goes_to_dashboard(client, login_client):
    response = login_client()
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/dashboard")


def test_login_with_wrong_password_shows_error(client):
    response = client.post(
        "/login",
        data={"email": "alex.johnson@example.com", "password": "wrong-pass"},
    )
    assert response.status_code == 401
    assert b"incorrect" in response.data


def test_logout_ends_the_session(client, login_client):
    login_client()
    client.get("/logout")
    assert client.get("/dashboard").status_code == 302


def _valid_registration_data(**overrides):
    data = {
        "first_name": "Ada",
        "last_name": "Lovelace",
        "email": "ada.lovelace@example.com",
        "password": "correct-horse-123",
        "confirm_password": "correct-horse-123",
        "terms": "on",
    }
    data.update(overrides)
    return data


def test_register_creates_client_with_hashed_password_and_logs_them_in(client, db):
    response = client.post("/register", data=_valid_registration_data())

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/dashboard")

    user = db.execute(
        "SELECT * FROM users WHERE email = ?", ("ada.lovelace@example.com",)
    ).fetchone()
    assert user is not None
    assert user["role"] == "client"
    assert user["first_name"] == "Ada"
    assert user["last_name"] == "Lovelace"
    assert user["password_hash"] != "correct-horse-123"
    assert check_password_hash(user["password_hash"], "correct-horse-123")

    # The newly registered user is authenticated and can visit the client area.
    assert client.get("/dashboard").status_code == 200


def test_register_normalizes_email(client, db):
    response = client.post(
        "/register",
        data=_valid_registration_data(email="  ADA.LOVELACE@EXAMPLE.COM  "),
    )
    assert response.status_code == 302
    assert db.execute(
        "SELECT id FROM users WHERE email = ?", ("ada.lovelace@example.com",)
    ).fetchone() is not None


def test_register_rejects_duplicate_email(client, db):
    response = client.post(
        "/register",
        data=_valid_registration_data(email="ALEX.JOHNSON@example.com"),
    )
    assert response.status_code == 200
    assert b"already exists" in response.data
    assert db.execute(
        "SELECT COUNT(*) AS count FROM users WHERE email = ?",
        ("alex.johnson@example.com",),
    ).fetchone()["count"] == 1


def test_register_rejects_invalid_email(client):
    response = client.post("/register", data=_valid_registration_data(email="not-an-email"))
    assert response.status_code == 200
    assert b"valid email" in response.data


def test_register_rejects_short_password(client):
    response = client.post(
        "/register",
        data=_valid_registration_data(password="short", confirm_password="short"),
    )
    assert response.status_code == 200
    assert b"at least 8 characters" in response.data


def test_register_rejects_password_mismatch(client):
    response = client.post(
        "/register",
        data=_valid_registration_data(confirm_password="a-different-password"),
    )
    assert response.status_code == 200
    assert b"Passwords do not match" in response.data


def test_register_requires_terms_acceptance(client):
    response = client.post("/register", data=_valid_registration_data(terms=""))
    assert response.status_code == 200
    assert b"accept the terms" in response.data


def test_register_requires_first_and_last_name(client):
    response = client.post(
        "/register",
        data=_valid_registration_data(first_name=" ", last_name=""),
    )
    assert response.status_code == 200
    assert b"first name" in response.data
    assert b"last name" in response.data


def test_register_preserves_non_password_values_after_validation_error(client):
    response = client.post(
        "/register",
        data=_valid_registration_data(
            first_name="Grace", email="invalid", password="short", confirm_password="short"
        ),
    )
    assert response.status_code == 200
    assert b'value="Grace"' in response.data
    assert b'value="invalid"' in response.data
    # Password values must never be repopulated into the HTML.
    assert b"correct-horse-123" not in response.data
