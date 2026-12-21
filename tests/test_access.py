import pytest


@pytest.mark.parametrize("path", ["/dashboard", "/loans", "/finances", "/apply", "/application", "/admin/"])
def test_private_pages_redirect_to_login(client, path):
    response = client.get(path)
    assert response.status_code == 302
    assert response.headers["Location"].startswith("/login")


def test_client_cannot_open_admin_portal(client, login_client):
    login_client()
    response = client.get("/admin/")
    assert response.status_code == 302
    assert response.headers["Location"] == "/dashboard"


def test_admin_can_open_admin_portal(client, login_admin):
    login_admin()
    assert client.get("/admin/").status_code == 200


def test_login_does_not_redirect_to_other_sites(client):
    response = client.post(
        "/login?next=//evil.example.com",
        data={"email": "alex.johnson@example.com", "password": "loanly123"},
    )
    assert response.headers["Location"] == "/dashboard"
