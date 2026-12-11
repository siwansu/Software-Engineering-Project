"""Tests for report calculations, insights and notifications."""
from datetime import date
from decimal import Decimal

import db
import utils
from routes.reports import build_report
from tests.conftest import add_transaction, category_id, user_id_for


def seed(client, app):
    groceries = category_id(app, "alice@example.com", "Groceries")
    transport = category_id(app, "alice@example.com", "Transport")
    salary = category_id(app, "alice@example.com", "Salary")
    today = date.today()
    first = date(today.year, today.month, 1).isoformat()
    add_transaction(client, salary, "2000.00", kind="income", day=first)
    add_transaction(client, groceries, "300.00", day=first)
    add_transaction(client, transport, "100.00", day=first)
    return groceries, transport, salary


def test_report_totals_and_categories(logged_in, app):
    seed(logged_in, app)
    uid = user_id_for(app, "alice@example.com")
    with app.app_context():
        report = build_report(uid, {"period": "monthly"})
    assert report["income"] == Decimal("2000.00")
    assert report["expense"] == Decimal("400.00")
    assert report["savings"] == Decimal("1600.00")
    assert report["savings_rate"] == Decimal("80.0")
    assert [c["name"] for c in report["expense_categories"]] == ["Groceries", "Transport"]
    assert report["count"] == 3


def test_report_category_filter_and_annual(logged_in, app):
    groceries, _, _ = seed(logged_in, app)
    uid = user_id_for(app, "alice@example.com")
    with app.app_context():
        filtered = build_report(uid, {"period": "annual", "category": str(groceries)})
        annual = build_report(uid, {"period": "annual", "year": str(date.today().year)})
    assert filtered["expense"] == Decimal("300.00")
    assert filtered["income"] == Decimal("0.00")
    assert annual["expense"] == Decimal("400.00")
    assert annual["trend_labels"] == [date.today().strftime("%Y-%m")]


def test_report_ignores_other_users_category_filter(client, app):
    from tests.conftest import login, register
    register(client, "Alice", "alice@example.com")
    register(client, "Bob", "bob@example.com")
    alice_cat = category_id(app, "alice@example.com", "Groceries")
    bob_uid = user_id_for(app, "bob@example.com")
    with app.app_context():
        report = build_report(bob_uid, {"category": str(alice_cat)})
    assert report["category_id"] is None


def test_report_page_renders(logged_in, app):
    seed(logged_in, app)
    page = logged_in.get("/reports/")
    assert page.status_code == 200 and b"2,000.00" in page.data
    assert logged_in.get("/reports/?period=custom&date_from=2020-01-01&date_to=2020-12-31").status_code == 200


def test_empty_report_has_no_division_errors(logged_in, app):
    uid = user_id_for(app, "alice@example.com")
    with app.app_context():
        report = build_report(uid, {})
    assert report["savings_rate"] is None
    assert logged_in.get("/reports/").status_code == 200


def test_dashboard_numbers_come_from_database(logged_in, app):
    seed(logged_in, app)
    page = logged_in.get("/dashboard").data
    assert b"2,000.00" in page and b"400.00" in page and b"1,600.00" in page


def test_notifications_can_be_read_and_deleted(logged_in, app):
    uid = user_id_for(app, "alice@example.com")
    with app.app_context():
        nid = db.query_one("SELECT id FROM notifications WHERE user_id = %s", (uid,))["id"]
    assert b"Notification deleted" in logged_in.post(
        "/notifications/{}/delete".format(nid), follow_redirects=True).data
    with app.app_context():
        from utils import create_notification
        create_notification(uid, "account", "A", "one", "k1")
        create_notification(uid, "account", "B", "two", "k2")
        create_notification(uid, "account", "B", "two", "k2")   # same key: ignored
        assert db.query_one("SELECT COUNT(*) AS n FROM notifications WHERE user_id = %s", (uid,))["n"] == 2
    logged_in.post("/notifications/read-all")
    with app.app_context():
        assert db.query_one("SELECT COUNT(*) AS n FROM notifications WHERE is_read = 0")["n"] == 0


def test_settings(logged_in, app):
    seed(logged_in, app)
    saved = logged_in.post("/settings/", data={"currency": "USD", "theme": "dark"},
                           follow_redirects=True)
    assert b"Settings saved" in saved.data
    assert b"$2,000.00" in logged_in.get("/dashboard").data
    assert logged_in.post("/settings/", data={"currency": "XXX", "theme": "light"}).status_code == 200
    assert logged_in.post("/settings/theme", data={"theme": "light"}).status_code == 200
