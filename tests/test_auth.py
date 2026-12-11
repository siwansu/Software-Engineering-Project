"""Tests for registration, login, logout, protected routes and CSRF."""
from unittest import mock

import mysql.connector
from werkzeug.security import check_password_hash

import db
from app import create_app
from tests.conftest import TEST_DB, login, register, user_id_for


def test_register_creates_user_with_hashed_password(client, app):
    response = register(client)
    assert b"Account created" in response.data
    with app.app_context():
        user = db.query_one("SELECT * FROM users WHERE email = %s", ("alice@example.com",))
        assert user["password_hash"] != "secret123"          # never plain text
        assert check_password_hash(user["password_hash"], "secret123")
        # default categories and settings were created for the new user
        cats = db.query_one("SELECT COUNT(*) AS n FROM categories WHERE user_id = %s", (user["id"],))
        assert cats["n"] == 16
        assert db.query_one("SELECT * FROM user_settings WHERE user_id = %s", (user["id"],))


def test_register_rejects_duplicate_email(client):
    register(client)
    response = register(client)
    assert b"already exists" in response.data


def test_register_validation_errors(client):
    bad_email = client.post("/register", data={
        "name": "A", "email": "not-an-email", "password": "secret123", "confirm_password": "secret123"})
    assert b"Invalid email" in bad_email.data
    mismatch = client.post("/register", data={
        "name": "A", "email": "a@example.com", "password": "secret123", "confirm_password": "different1"})
    assert b"Passwords must match" in mismatch.data
    weak = client.post("/register", data={
        "name": "A", "email": "a@example.com", "password": "onlyletters", "confirm_password": "onlyletters"})
    assert b"at least one letter and one number" in weak.data
    missing = client.post("/register", data={"name": "", "email": "", "password": "", "confirm_password": ""})
    assert b"This field is required" in missing.data


def test_login_success_and_logout(client):
    register(client)
    response = login(client)
    assert b"Dashboard" in response.data
    out = client.post("/logout", follow_redirects=True)
    assert b"logged out" in out.data
    # after logout the dashboard is protected again
    assert client.get("/dashboard").status_code == 302


def test_login_invalid_credentials(client):
    register(client)
    wrong_password = login(client, password="wrongpass1")
    assert b"Invalid email or password" in wrong_password.data
    unknown_user = login(client, email="nobody@example.com")
    assert b"Invalid email or password" in unknown_user.data


def test_protected_routes_redirect_to_login(client):
    for path in ["/dashboard", "/transactions/", "/transactions/add", "/categories/",
                 "/reports/", "/notifications/",
                 "/settings/", "/profile/"]:
        response = client.get(path)
        assert response.status_code == 302, path
        assert "/login" in response.headers["Location"], path


def test_csrf_blocks_post_without_token():
    protected_app = create_app({"TESTING": True, "DB_NAME": TEST_DB, "SECRET_KEY": "x"})
    response = protected_app.test_client().post("/login", data={"email": "a@b.com", "password": "x"})
    assert response.status_code == 400


def test_database_error_during_registration_is_friendly(client):
    with mock.patch("db.execute", side_effect=mysql.connector.Error("secret db detail")):
        response = client.post("/register", data={
            "name": "Bob", "email": "bob@example.com", "password": "secret123",
            "confirm_password": "secret123"})
    assert b"could not create your account" in response.data
    assert b"secret db detail" not in response.data


def test_unexpected_database_failure_shows_safe_500_page(logged_in):
    with mock.patch("db.query_all", side_effect=mysql.connector.Error("password=hunter2")):
        response = logged_in.get("/transactions/")
    assert response.status_code == 500
    assert b"hunter2" not in response.data
    assert b"Something went wrong" in response.data


def test_change_password(logged_in):
    wrong = logged_in.post("/profile/password", data={
        "current_password": "nope12345", "new_password": "newsecret1", "confirm_password": "newsecret1"})
    assert b"Current password is incorrect" in wrong.data
    ok = logged_in.post("/profile/password", data={
        "current_password": "secret123", "new_password": "newsecret1", "confirm_password": "newsecret1"},
        follow_redirects=True)
    assert b"Password changed" in ok.data
    logged_in.post("/logout")
    assert b"Dashboard" in login(logged_in, password="newsecret1").data


def test_delete_account_requires_password_and_confirmation(logged_in, app):
    refused = logged_in.post("/settings/delete-account", data={"password": "secret123", "confirm_text": "no"},
                             follow_redirects=True)
    assert b"Account not deleted" in refused.data
    done = logged_in.post("/settings/delete-account", data={"password": "secret123", "confirm_text": "DELETE"},
                          follow_redirects=True)
    assert b"deleted" in done.data
    with app.app_context():
        assert db.query_one("SELECT id FROM users WHERE email = %s", ("alice@example.com",)) is None
        assert db.query_one("SELECT COUNT(*) AS n FROM categories")["n"] == 0
