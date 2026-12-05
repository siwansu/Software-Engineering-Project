"""Dashboard page: summary numbers, recent transactions and notifications."""
from datetime import date

from flask import Blueprint, render_template

import db
import utils
from utils import current_user_id, login_required, month_end, month_start

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
@login_required
def index():
    user_id = current_user_id()
    today = date.today()

    total_income, total_expense = utils.get_totals(user_id)
    month_income, month_expense = utils.get_totals(
        user_id, month_start(today), month_end(today))

    notifications = db.query_all(
        "SELECT * FROM notifications WHERE user_id = %s ORDER BY created_at DESC, id DESC LIMIT 4",
        (user_id,))

    return render_template(
        "dashboard.html",
        total_income=total_income,
        total_expense=total_expense,
        balance=total_income - total_expense,
        month_income=month_income,
        month_expense=month_expense,
        month_savings=month_income - month_expense,
        recent=utils.get_recent_transactions(user_id, 6),
        notifications=notifications,
        month_label=today.strftime("%B %Y"),
    )
