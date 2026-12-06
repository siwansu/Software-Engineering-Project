"""Shared test setup.

The tests use a REAL MySQL/MariaDB server (for example XAMPP's) but a separate
database called "expense_tracker_test", so your real data is never touched.
The test database is created automatically from database/expense_tracker.sql.
"""
import os
import re
import sys
from datetime import date

import mysql.connector
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app  # noqa: E402
from config import Config  # noqa: E402

TEST_DB = "expense_tracker_test"
SQL_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "database", "expense_tracker.sql")


def connect(database=None):
    return mysql.connector.connect(
        host=Config.DB_HOST, port=Config.DB_PORT, user=Config.DB_USER,
        password=Config.DB_PASSWORD, database=database)


@pytest.fixture(scope="session", autouse=True)
def create_test_database():
    """Build the test database once per test run."""
    try:
        connection = connect()
    except mysql.connector.Error as error:
        pytest.exit("Cannot connect to MySQL - start it in XAMPP first ({})".format(error))
    with open(SQL_FILE, encoding="utf-8") as handle:
        sql = handle.read()
    sql = sql.replace("expense_tracker", TEST_DB)
    sql = "\n".join(line for line in sql.splitlines() if not line.strip().startswith("--"))
    cursor = connection.cursor()
    cursor.execute("DROP DATABASE IF EXISTS " + TEST_DB)
    for statement in sql.split(";"):
        if statement.strip():
            cursor.execute(statement)
    connection.commit()
    cursor.close()
    connection.close()
    yield


@pytest.fixture()
def app():
    application = create_app({"TESTING": True, "DB_NAME": TEST_DB, "WTF_CSRF_ENABLED": False,
                              "SECRET_KEY": "test-secret"})
    yield application
    # Remove all data between tests (transactions first because of RESTRICT keys)
    connection = connect(TEST_DB)
    cursor = connection.cursor()
    cursor.execute("DELETE FROM transactions")
    cursor.execute("DELETE FROM users")
    connection.commit()
    cursor.close()
    connection.close()


@pytest.fixture()
def client(app):
    return app.test_client()


def register(client, name="Alice", email="alice@example.com", password="secret123"):
    return client.post("/register", data={
        "name": name, "email": email, "password": password, "confirm_password": password},
        follow_redirects=True)


def login(client, email="alice@example.com", password="secret123"):
    return client.post("/login", data={"email": email, "password": password}, follow_redirects=True)


@pytest.fixture()
def logged_in(client):
    """A client that is registered and logged in as Alice."""
    register(client)
    login(client)
    return client


def user_id_for(app, email):
    with app.app_context():
        import db
        return db.query_one("SELECT id FROM users WHERE email = %s", (email,))["id"]


def category_id(app, email, name):
    """Look up a default category id for a user."""
    with app.app_context():
        import db
        row = db.query_one(
            "SELECT c.id FROM categories c JOIN users u ON u.id = c.user_id "
            "WHERE u.email = %s AND c.name = %s", (email, name))
        return row["id"]


def add_transaction(client, cat_id, amount="25.00", kind="expense", day=None, description="Test"):
    day = day or date.today().isoformat()
    return client.post("/transactions/add", data={
        "type": kind, "amount": amount, "category_id": cat_id,
        "transaction_date": day, "payment_method": "Cash", "description": description},
        follow_redirects=True)
