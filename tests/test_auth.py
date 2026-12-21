def test_passwords_are_stored_hashed(db):
    stored = db.execute(
        "SELECT password_hash FROM users WHERE email = 'alex.johnson@example.com'"
    ).fetchone()["password_hash"]
    assert stored != "loanly123"
    assert stored.startswith(("scrypt:", "pbkdf2:"))


def test_login_with_correct_password_goes_to_dashboard(client, login_client):
    response = login_client()
    assert response.status_code == 302
    assert response.headers["Location"] == "/dashboard"


def test_login_with_wrong_password_shows_error(client):
    response = client.post("/login", data={"email": "alex.johnson@example.com", "password": "wrong-pass"})
    assert response.status_code == 401
    assert b"incorrect" in response.data


def test_logout_ends_the_session(client, login_client):
    login_client()
    client.get("/logout")
    assert client.get("/dashboard").status_code == 302
