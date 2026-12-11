"""Add, view, edit, delete, search and filter transactions."""
from flask import (Blueprint, abort, current_app, flash, redirect,
                   render_template, request, url_for)

import db
from forms import TransactionForm
from utils import (create_notification, current_user_id, format_money,
                   get_categories, get_category, login_required, parse_date,
                   parse_int)

transactions_bp = Blueprint("transactions", __name__, url_prefix="/transactions")

# Only these sort options are allowed (we never put raw user text into SQL)
SORT_OPTIONS = {
    "date_desc": "t.transaction_date DESC, t.id DESC",
    "date_asc": "t.transaction_date ASC, t.id ASC",
    "amount_desc": "t.amount DESC",
    "amount_asc": "t.amount ASC",
}


def build_filters(user_id, args):
    """Turn the query-string filters into a WHERE clause + parameters."""
    where = ["t.user_id = %s"]
    params = [user_id]

    search = (args.get("q") or "").strip()
    if search:
        where.append("(t.description LIKE %s OR c.name LIKE %s)")
        params.extend(["%" + search + "%", "%" + search + "%"])

    kind = args.get("type")
    if kind in ("income", "expense"):
        where.append("t.type = %s")
        params.append(kind)

    category_id = parse_int(args.get("category"))
    if category_id:
        where.append("t.category_id = %s")
        params.append(category_id)

    date_from = parse_date(args.get("date_from"))
    if date_from:
        where.append("t.transaction_date >= %s")
        params.append(date_from)

    date_to = parse_date(args.get("date_to"))
    if date_to:
        where.append("t.transaction_date <= %s")
        params.append(date_to)

    return " AND ".join(where), params


def category_choices(user_id):
    """Dropdown choices; render_kw adds data-type so JavaScript can filter them."""
    choices = []
    for cat in get_categories(user_id):
        choices.append((cat["id"], "{} ({})".format(cat["name"], cat["type"]),
                        {"data-type": cat["type"]}))
    return choices


@transactions_bp.route("/")
@login_required
def list_transactions():
    user_id = current_user_id()
    where, params = build_filters(user_id, request.args)

    sort_key = request.args.get("sort", "date_desc")
    order_by = SORT_OPTIONS.get(sort_key, SORT_OPTIONS["date_desc"])

    per_page = current_app.config["PER_PAGE"]
    page = max(parse_int(request.args.get("page"), 1), 1)

    count_row = db.query_one(
        "SELECT COUNT(*) AS n FROM transactions t JOIN categories c ON c.id = t.category_id "
        "WHERE " + where, tuple(params))
    total = count_row["n"]
    pages = max((total + per_page - 1) // per_page, 1)
    page = min(page, pages)

    rows = db.query_all(
        "SELECT t.*, c.name AS category_name, c.icon, c.color "
        "FROM transactions t JOIN categories c ON c.id = t.category_id "
        "WHERE " + where + " ORDER BY " + order_by + " LIMIT %s OFFSET %s",
        tuple(params + [per_page, (page - 1) * per_page]))

    # Keep filters when moving between pages
    filter_args = {k: v for k, v in request.args.items() if k != "page" and v}

    return render_template(
        "transactions.html", transactions=rows, total=total, page=page, pages=pages,
        categories=get_categories(user_id), filter_args=filter_args,
        args=request.args, sort_key=sort_key)


@transactions_bp.route("/add", methods=["GET", "POST"])
@login_required
def add_transaction():
    user_id = current_user_id()
    form = TransactionForm()
    form.category_id.choices = category_choices(user_id)

    if request.method == "GET":
        preset_date = parse_date(request.args.get("date"))
        if preset_date:
            form.transaction_date.data = preset_date

    if form.validate_on_submit():
        error = check_category(user_id, form)
        if error:
            flash(error, "danger")
        else:
            db.execute(
                "INSERT INTO transactions (user_id, category_id, type, amount, description, "
                "transaction_date, payment_method) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (user_id, form.category_id.data, form.type.data, form.amount.data,
                 (form.description.data or "").strip(), form.transaction_date.data,
                 form.payment_method.data))
            category = get_category(user_id, form.category_id.data)
            label = form.type.data.capitalize()
            desc = (form.description.data or "").strip()
            create_notification(
                user_id, "transaction",
                "{} added".format(label),
                "{} of {} in {}{}".format(
                    format_money(form.amount.data), label.lower(),
                    category["name"] if category else "a category",
                    " - " + desc if desc else ""),
                None)
            flash("Transaction added.", "success")
            return redirect(url_for("transactions.list_transactions"))
    return render_template("transaction_form.html", form=form, editing=False)


@transactions_bp.route("/<int:transaction_id>/edit", methods=["GET", "POST"])
@login_required
def edit_transaction(transaction_id):
    user_id = current_user_id()
    # Ownership check: the WHERE clause includes user_id
    transaction = db.query_one(
        "SELECT * FROM transactions WHERE id = %s AND user_id = %s", (transaction_id, user_id))
    if transaction is None:
        abort(404)

    form = TransactionForm(obj=transaction)
    form.category_id.choices = category_choices(user_id)

    if form.validate_on_submit():
        error = check_category(user_id, form)
        if error:
            flash(error, "danger")
        else:
            db.execute(
                "UPDATE transactions SET category_id = %s, type = %s, amount = %s, "
                "description = %s, transaction_date = %s, payment_method = %s "
                "WHERE id = %s AND user_id = %s",
                (form.category_id.data, form.type.data, form.amount.data,
                 (form.description.data or "").strip(), form.transaction_date.data,
                 form.payment_method.data, transaction_id, user_id))
            flash("Transaction updated.", "success")
            return redirect(url_for("transactions.list_transactions"))
    return render_template("transaction_form.html", form=form, editing=True,
                           transaction_id=transaction_id)


@transactions_bp.route("/<int:transaction_id>/delete", methods=["POST"])
@login_required
def delete_transaction(transaction_id):
    user_id = current_user_id()
    transaction = db.query_one(
        "SELECT id FROM transactions WHERE id = %s AND user_id = %s", (transaction_id, user_id))
    if transaction is None:
        abort(404)
    db.execute("DELETE FROM transactions WHERE id = %s AND user_id = %s", (transaction_id, user_id))
    flash("Transaction deleted.", "info")
    return redirect(url_for("transactions.list_transactions"))


def check_category(user_id, form):
    """The category must belong to this user and match the transaction type."""
    category = get_category(user_id, form.category_id.data)
    if category is None:
        return "That category does not exist."
    if category["type"] != form.type.data:
        return "Please choose a {} category for an {} transaction.".format(
            form.type.data, form.type.data)
    if form.transaction_date.data and form.transaction_date.data.year < 1970:
        return "Please enter a realistic date."
    return None
