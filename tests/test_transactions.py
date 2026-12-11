"""Tests for adding, editing, deleting, filtering transactions and user data isolation."""
from datetime import date, timedelta

import db
from tests.conftest import add_transaction, category_id, login, register


def count_transactions(app, email="alice@example.com"):
    with app.app_context():
        return db.query_one(
            "SELECT COUNT(*) AS n FROM transactions t JOIN users u ON u.id = t.user_id "
            "WHERE u.email = %s", (email,))["n"]


def test_create_transaction(logged_in, app):
    cat = category_id(app, "alice@example.com", "Groceries")
    response = add_transaction(logged_in, cat, "12.50")
    assert b"Transaction added" in response.data
    assert count_transactions(app) == 1
    with app.app_context():
        row = db.query_one("SELECT amount, type FROM transactions")
        assert str(row["amount"]) == "12.50"
        assert row["type"] == "expense"


def test_edit_transaction(logged_in, app):
    cat = category_id(app, "alice@example.com", "Groceries")
    add_transaction(logged_in, cat, "10.00")
    with app.app_context():
        tid = db.query_one("SELECT id FROM transactions")["id"]
    response = logged_in.post("/transactions/{}/edit".format(tid), data={
        "type": "expense", "amount": "99.99", "category_id": cat,
        "transaction_date": date.today().isoformat(), "payment_method": "Debit Card",
        "description": "Updated"}, follow_redirects=True)
    assert b"Transaction updated" in response.data
    with app.app_context():
        row = db.query_one("SELECT amount, description FROM transactions WHERE id = %s", (tid,))
        assert str(row["amount"]) == "99.99"
        assert row["description"] == "Updated"


def test_delete_transaction(logged_in, app):
    cat = category_id(app, "alice@example.com", "Groceries")
    add_transaction(logged_in, cat)
    with app.app_context():
        tid = db.query_one("SELECT id FROM transactions")["id"]
    response = logged_in.post("/transactions/{}/delete".format(tid), follow_redirects=True)
    assert b"Transaction deleted" in response.data
    assert count_transactions(app) == 0


def test_invalid_transaction_input_is_rejected(logged_in, app):
    cat = category_id(app, "alice@example.com", "Groceries")
    salary = category_id(app, "alice@example.com", "Salary")
    for bad_amount in ["-5", "0", "abc", "", "1e500"]:
        add_transaction(logged_in, cat, bad_amount)
    add_transaction(logged_in, cat, "10", day="not-a-date")
    # an income category cannot be used for an expense
    mismatch = add_transaction(logged_in, salary, "10", kind="expense")
    assert b"Please choose a expense category" in mismatch.data or b"choose a" in mismatch.data
    # a category id that does not exist
    add_transaction(logged_in, 999999, "10")
    assert count_transactions(app) == 0


def test_search_filter_sort_and_pagination(logged_in, app):
    groceries = category_id(app, "alice@example.com", "Groceries")
    salary = category_id(app, "alice@example.com", "Salary")
    for i in range(12):
        add_transaction(logged_in, groceries, "{}.00".format(i + 1), description="Shop {}".format(i))
    add_transaction(logged_in, salary, "1000.00", kind="income", description="Pay day")

    only_income = logged_in.get("/transactions/?type=income")
    assert b"Pay day" in only_income.data and b"Shop 1" not in only_income.data

    searched = logged_in.get("/transactions/?q=Pay")
    assert b"Pay day" in searched.data and b"Shop 3" not in searched.data

    by_category = logged_in.get("/transactions/?category={}".format(salary))
    assert b"Pay day" in by_category.data

    future = (date.today() + timedelta(days=5)).isoformat()
    assert b"No transactions found" in logged_in.get("/transactions/?date_from=" + future).data

    page1 = logged_in.get("/transactions/")           # 13 records, 10 per page
    page2 = logged_in.get("/transactions/?page=2")
    assert b"Page" in page1.data or b"pagination" in page1.data
    assert page1.data != page2.data

    biggest_first = logged_in.get("/transactions/?sort=amount_desc")
    assert biggest_first.data.index(b"1,000.00") < biggest_first.data.index(b"Shop 11")


def test_users_cannot_access_each_others_data(client, app):
    # Alice creates a transaction
    register(client, "Alice", "alice@example.com")
    login(client, "alice@example.com")
    alice_cat = category_id(app, "alice@example.com", "Groceries")
    add_transaction(client, alice_cat, "42.00", description="Alice private purchase")
    with app.app_context():
        tid = db.query_one("SELECT id FROM transactions")["id"]
    client.post("/logout")

    # Bob cannot see, edit or delete it
    register(client, "Bob", "bob@example.com")
    login(client, "bob@example.com")
    assert b"Alice private purchase" not in client.get("/transactions/").data
    assert client.get("/transactions/{}/edit".format(tid)).status_code == 404
    assert client.post("/transactions/{}/delete".format(tid)).status_code == 404
    # Bob cannot use Alice's category for his own transaction either
    bad = add_transaction(client, alice_cat, "5.00")
    assert b"does not exist" in bad.data or b"Not a valid choice" in bad.data
    assert count_transactions(app, "bob@example.com") == 0
    assert count_transactions(app, "alice@example.com") == 1


def test_category_in_use_cannot_be_deleted_without_replacement(logged_in, app):
    groceries = category_id(app, "alice@example.com", "Groceries")
    transport = category_id(app, "alice@example.com", "Transport")
    add_transaction(logged_in, groceries)
    refused = logged_in.post("/categories/{}/delete".format(groceries), data={})
    assert b"replacement" in refused.data.lower()
    with app.app_context():
        assert db.query_one("SELECT id FROM categories WHERE id = %s", (groceries,))
    done = logged_in.post("/categories/{}/delete".format(groceries),
                          data={"replacement": transport}, follow_redirects=True)
    assert b"Category deleted" in done.data
    with app.app_context():
        assert db.query_one("SELECT category_id FROM transactions")["category_id"] == transport
