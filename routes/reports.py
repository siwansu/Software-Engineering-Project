"""Financial reports page (income, expense, monthly, annual, category, trends).

The report calculations live here so the page is easy to find.
"""
from datetime import date, datetime

from flask import Blueprint, render_template, request

import db
from utils import (ZERO, current_user_id, expense_by_category, get_categories,
                   login_required, money, month_end, parse_date,
                   parse_int, percentage)

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")

PERIODS = ("monthly", "annual", "custom")


def resolve_period(args):
    """Work out (period, start, end, title) from the query-string values."""
    period = args.get("period", "monthly")
    if period not in PERIODS:
        period = "monthly"
    today = date.today()

    if period == "annual":
        year = parse_int(args.get("year"), today.year)
        year = min(max(year, 2000), 2100)
        return period, date(year, 1, 1), date(year, 12, 31), "Annual report {}".format(year)

    if period == "custom":
        start = parse_date(args.get("date_from")) or date(today.year, 1, 1)
        end = parse_date(args.get("date_to")) or today
        if end < start:
            start, end = end, start
        return period, start, end, "Report {} to {}".format(
            start.strftime("%d %b %Y"), end.strftime("%d %b %Y"))

    try:
        first = datetime.strptime(args.get("month", ""), "%Y-%m").date()
    except ValueError:
        first = date(today.year, today.month, 1)
    return period, first, month_end(first), "Monthly report {}".format(first.strftime("%B %Y"))


def build_report(user_id, args):
    """Return a dictionary with everything the report needs."""
    period, start, end, title = resolve_period(args)
    category_id = parse_int(args.get("category"))
    if category_id:
        # Ownership check: ignore a category id that is not this user's
        owned = db.query_one("SELECT id FROM categories WHERE id = %s AND user_id = %s",
                             (category_id, user_id))
        if owned is None:
            category_id = None

    # Totals (respecting the category filter)
    sql = ("SELECT type, SUM(amount) AS total, COUNT(*) AS n FROM transactions "
           "WHERE user_id = %s AND transaction_date >= %s AND transaction_date <= %s")
    params = [user_id, start, end]
    if category_id:
        sql += " AND category_id = %s"
        params.append(category_id)
    sql += " GROUP BY type"

    income = ZERO
    expense = ZERO
    count = 0
    for row in db.query_all(sql, tuple(params)):
        count += row["n"]
        if row["type"] == "income":
            income = money(row["total"])
        else:
            expense = money(row["total"])

    # Trend: per day for one month, otherwise per month
    # SQL adds up each day; Python then groups the days into days or months
    if period == "monthly":
        label_format = "%Y-%m-%d"
    else:
        label_format = "%Y-%m"
    trend_sql = ("SELECT transaction_date AS day, type, SUM(amount) AS total FROM transactions "
                 "WHERE user_id = %s AND transaction_date >= %s AND transaction_date <= %s")
    trend_params = [user_id, start, end]
    if category_id:
        trend_sql += " AND category_id = %s"
        trend_params.append(category_id)
    trend_sql += " GROUP BY transaction_date, type ORDER BY transaction_date"

    buckets = {}
    for row in db.query_all(trend_sql, tuple(trend_params)):
        label = row["day"].strftime(label_format)
        entry = buckets.setdefault(label, {"income": ZERO, "expense": ZERO})
        entry[row["type"]] += money(row["total"])
    labels = sorted(buckets)

    savings = income - expense
    transactions = db.query_all(
        "SELECT t.*, c.name AS category_name FROM transactions t "
        "JOIN categories c ON c.id = t.category_id "
        "WHERE t.user_id = %s AND t.transaction_date >= %s AND t.transaction_date <= %s"
        + (" AND t.category_id = %s" if category_id else "")
        + " ORDER BY t.transaction_date, t.id",
        tuple(params[:3] + ([category_id] if category_id else [])))

    return {
        "period": period, "start": start, "end": end, "title": title,
        "category_id": category_id,
        "income": income, "expense": expense, "savings": savings,
        "savings_rate": percentage(savings, income) if income > 0 else None,
        "count": count,
        "expense_categories": expense_by_category(user_id, start, end, category_id, "expense"),
        "income_categories": expense_by_category(user_id, start, end, category_id, "income"),
        "trend_labels": labels,
        "trend_income": [buckets[b]["income"] for b in labels],
        "trend_expense": [buckets[b]["expense"] for b in labels],
        "transactions": transactions,
    }


@reports_bp.route("/")
@login_required
def index():
    user_id = current_user_id()
    report = build_report(user_id, request.args)

    trend_chart = {
        "type": "line",
        "data": {
            "labels": report["trend_labels"],
            "datasets": [
                {"label": "Income", "data": [float(v) for v in report["trend_income"]],
                 "borderColor": "#16a34a", "backgroundColor": "rgba(22,163,74,0.15)", "tension": 0.3, "fill": True},
                {"label": "Expenses", "data": [float(v) for v in report["trend_expense"]],
                 "borderColor": "#dc2626", "backgroundColor": "rgba(220,38,38,0.12)", "tension": 0.3, "fill": True},
            ],
        },
    }
    comparison_chart = {
        "type": "bar",
        "data": {
            "labels": ["Income", "Expenses", "Savings"],
            "datasets": [{"label": "Amount",
                          "data": [float(report["income"]), float(report["expense"]), float(report["savings"])],
                          "backgroundColor": ["#16A34A", "#DC2626", "#2563EB"], "borderRadius": 4}],
        },
    }
    category_chart = {
        "type": "doughnut",
        "data": {
            "labels": [c["name"] for c in report["expense_categories"]],
            "datasets": [{"data": [float(c["total"]) for c in report["expense_categories"]],
                          "backgroundColor": [c["color"] for c in report["expense_categories"]]}],
        },
    }

    today = date.today()
    return render_template(
        "reports.html", report=report, args=request.args,
        categories=get_categories(user_id),
        trend_chart=trend_chart, comparison_chart=comparison_chart, category_chart=category_chart,
        default_month=today.strftime("%Y-%m"), default_year=today.year)
