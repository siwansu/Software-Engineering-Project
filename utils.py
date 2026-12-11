"""Small helper functions used by many routes."""
import calendar
from datetime import date, datetime
from decimal import Decimal
from functools import wraps

from flask import flash, g, redirect, session, url_for

import db
from config import CURRENCIES


# ------------------------------------------------------------------
# Login protection
# ------------------------------------------------------------------
def login_required(view):
    """Decorator: send visitors who are not logged in to the login page."""
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped_view


def current_user_id():
    return session["user_id"]


# ------------------------------------------------------------------
# Parsing and validation helpers (all validation happens in Python)
# ------------------------------------------------------------------
def parse_date(text):
    """Convert "2026-03-25" to a date. Return None if invalid or empty."""
    if not text:
        return None
    try:
        return datetime.strptime(str(text).strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def parse_int(text, default=None):
    try:
        return int(text)
    except (TypeError, ValueError):
        return default


# ------------------------------------------------------------------
# Date helpers
# ------------------------------------------------------------------
def month_start(day):
    """First day of the month that contains `day`."""
    return date(day.year, day.month, 1)


def month_end(day):
    """Last day of the month that contains `day`."""
    last_day = calendar.monthrange(day.year, day.month)[1]
    return date(day.year, day.month, last_day)


# ------------------------------------------------------------------
# Money formatting
# ------------------------------------------------------------------
def format_money(value, symbol=None):
    """Format 1234.5 as "£1,234.50"."""
    if symbol is None:
        symbol = getattr(g, "currency_symbol", "£")
    if value is None:
        value = 0
    value = Decimal(value)
    sign = "-" if value < 0 else ""
    return "{}{}{:,.2f}".format(sign, symbol, abs(value))


# ------------------------------------------------------------------
# User settings, categories, notifications
# ------------------------------------------------------------------
def get_user_settings(user_id):
    settings = db.query_one("SELECT * FROM user_settings WHERE user_id = %s", (user_id,))
    if settings is None:
        # Safety net: create default settings if they are missing
        db.execute("INSERT INTO user_settings (user_id) VALUES (%s)", (user_id,))
        settings = db.query_one("SELECT * FROM user_settings WHERE user_id = %s", (user_id,))
    return settings


def currency_symbol(code):
    return CURRENCIES.get(code, "£")


def get_categories(user_id, category_type=None):
    """Return the user's categories, optionally only 'income' or 'expense'."""
    if category_type in ("income", "expense"):
        return db.query_all(
            "SELECT * FROM categories WHERE user_id = %s AND type = %s ORDER BY name",
            (user_id, category_type))
    return db.query_all(
        "SELECT * FROM categories WHERE user_id = %s ORDER BY type, name", (user_id,))


def get_category(user_id, category_id):
    """Fetch one category ONLY if it belongs to this user (ownership check)."""
    return db.query_one(
        "SELECT * FROM categories WHERE id = %s AND user_id = %s", (category_id, user_id))


def create_default_categories(user_id):
    """Copy the default categories into a new user's account."""
    db.run_in_transaction([(
        "INSERT INTO categories (user_id, name, type, icon, color) "
        "SELECT %s, name, type, icon, color FROM default_categories", (user_id,))])


def create_notification(user_id, kind, title, message, dedupe_key=None):
    """Store a notification in MySQL.

    kind is "account" or "transaction".
    If dedupe_key already exists for this user, nothing is added.
    """
    # INSERT IGNORE skips the row if the unique (user_id, dedupe_key) already exists
    db.execute(
        "INSERT IGNORE INTO notifications (user_id, type, title, message, dedupe_key) "
        "VALUES (%s, %s, %s, %s, %s)",
        (user_id, kind, title, message, dedupe_key))


# ------------------------------------------------------------------
# Money and percentage helpers
# ------------------------------------------------------------------
ZERO = Decimal("0.00")


def money(value):
    """Turn a database value (or None) into a Decimal."""
    if value is None:
        return ZERO
    return Decimal(value)


def percentage(part, whole):
    """part / whole as a percentage, safe when whole is zero."""
    if not whole:
        return Decimal("0")
    return (Decimal(part) / Decimal(whole) * 100).quantize(Decimal("0.1"))


# ------------------------------------------------------------------
# Totals
# ------------------------------------------------------------------
def get_totals(user_id, start=None, end=None):
    """Return (income, expense) for the user, optionally inside a date range."""
    sql = ("SELECT type, SUM(amount) AS total FROM transactions WHERE user_id = %s")
    params = [user_id]
    if start:
        sql += " AND transaction_date >= %s"
        params.append(start)
    if end:
        sql += " AND transaction_date <= %s"
        params.append(end)
    sql += " GROUP BY type"

    income = ZERO
    expense = ZERO
    for row in db.query_all(sql, tuple(params)):
        if row["type"] == "income":
            income = money(row["total"])
        else:
            expense = money(row["total"])
    return income, expense


def get_recent_transactions(user_id, limit=6):
    return db.query_all(
        "SELECT t.*, c.name AS category_name, c.icon, c.color "
        "FROM transactions t JOIN categories c ON c.id = t.category_id "
        "WHERE t.user_id = %s ORDER BY t.transaction_date DESC, t.id DESC LIMIT %s",
        (user_id, limit))


def expense_by_category(user_id, start, end, category_id=None, kind="expense"):
    """Total per category for a date range. Returns list of dicts."""
    sql = ("SELECT c.id, c.name, c.color, c.icon, SUM(t.amount) AS total "
           "FROM transactions t JOIN categories c ON c.id = t.category_id "
           "WHERE t.user_id = %s AND t.type = %s "
           "AND t.transaction_date >= %s AND t.transaction_date <= %s")
    params = [user_id, kind, start, end]
    if category_id:
        sql += " AND t.category_id = %s"
        params.append(category_id)
    sql += " GROUP BY c.id, c.name, c.color, c.icon ORDER BY total DESC"
    rows = db.query_all(sql, tuple(params))
    for row in rows:
        row["total"] = money(row["total"])
    return rows
