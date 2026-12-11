"""Create, edit and delete categories."""
import re

from flask import (Blueprint, abort, flash, redirect, render_template, request,
                   url_for)

import db
from config import CATEGORY_ICONS
from utils import (current_user_id, get_categories, get_category, login_required,
                   parse_int)

categories_bp = Blueprint("categories", __name__, url_prefix="/categories")

COLOR_PATTERN = re.compile(r"^#[0-9a-fA-F]{6}$")


def read_category_form(user_id, category_id=None):
    """Validate the posted category form. Returns (data, errors)."""
    name = (request.form.get("name") or "").strip()
    kind = request.form.get("type")
    # The "new category" form no longer asks for these, so use defaults.
    # The edit form still sends its own values.
    icon = request.form.get("icon") or CATEGORY_ICONS[0]
    color = request.form.get("color") or "#4f46e5"
    errors = []

    if not name or len(name) > 60:
        errors.append("Name is required (maximum 60 characters).")
    if kind not in ("income", "expense"):
        errors.append("Choose income or expense.")
    if icon not in CATEGORY_ICONS:
        errors.append("Choose an icon from the list.")
    if not COLOR_PATTERN.match(color):
        errors.append("Choose a valid colour.")

    if not errors:
        duplicate = db.query_one(
            "SELECT id FROM categories WHERE user_id = %s AND name = %s AND type = %s AND id <> %s",
            (user_id, name, kind, category_id or 0))
        if duplicate:
            errors.append("You already have a {} category with that name.".format(kind))
    return {"name": name, "type": kind, "icon": icon, "color": color}, errors


@categories_bp.route("/")
@login_required
def list_categories():
    user_id = current_user_id()
    rows = db.query_all(
        "SELECT c.*, COUNT(t.id) AS usage_count FROM categories c "
        "LEFT JOIN transactions t ON t.category_id = c.id "
        "WHERE c.user_id = %s GROUP BY c.id ORDER BY c.type, c.name", (user_id,))
    return render_template(
        "categories.html",
        income_categories=[c for c in rows if c["type"] == "income"],
        expense_categories=[c for c in rows if c["type"] == "expense"])


@categories_bp.route("/add", methods=["POST"])
@login_required
def add_category():
    user_id = current_user_id()
    data, errors = read_category_form(user_id)
    if errors:
        for message in errors:
            flash(message, "danger")
    else:
        db.execute("INSERT INTO categories (user_id, name, type, icon, color) "
                   "VALUES (%s, %s, %s, %s, %s)",
                   (user_id, data["name"], data["type"], data["icon"], data["color"]))
        flash("Category created.", "success")
    return redirect(url_for("categories.list_categories"))


@categories_bp.route("/<int:category_id>/edit", methods=["GET", "POST"])
@login_required
def edit_category(category_id):
    user_id = current_user_id()
    category = get_category(user_id, category_id)
    if category is None:
        abort(404)

    if request.method == "POST":
        data, errors = read_category_form(user_id, category_id)
        if errors:
            for message in errors:
                flash(message, "danger")
        else:
            # Changing the type would break existing transactions, so block it if used
            used = db.query_one(
                "SELECT COUNT(*) AS n FROM transactions WHERE category_id = %s", (category_id,))["n"]
            if used and data["type"] != category["type"]:
                flash("This category has transactions, so its type cannot be changed.", "danger")
                return redirect(url_for("categories.edit_category", category_id=category_id))
            db.execute("UPDATE categories SET name = %s, type = %s, icon = %s, color = %s "
                       "WHERE id = %s AND user_id = %s",
                       (data["name"], data["type"], data["icon"], data["color"], category_id, user_id))
            flash("Category updated.", "success")
            return redirect(url_for("categories.list_categories"))
    return render_template("category_edit.html", category=category, icons=CATEGORY_ICONS)


@categories_bp.route("/<int:category_id>/delete", methods=["GET", "POST"])
@login_required
def delete_category(category_id):
    """Delete a category. If it is in use, the user must pick a replacement."""
    user_id = current_user_id()
    category = get_category(user_id, category_id)
    if category is None:
        abort(404)

    used = db.query_one(
        "SELECT COUNT(*) AS n FROM transactions WHERE category_id = %s AND user_id = %s",
        (category_id, user_id))["n"]

    alternatives = [c for c in get_categories(user_id, category["type"]) if c["id"] != category_id]

    if request.method == "POST":
        if used:
            replacement = get_category(user_id, parse_int(request.form.get("replacement")))
            if replacement is None or replacement["type"] != category["type"] or replacement["id"] == category_id:
                flash("Choose a replacement category of the same type.", "danger")
                return render_template("category_delete.html", category=category,
                                       used=used, alternatives=alternatives)
            # Move everything and delete together, or not at all
            db.run_in_transaction([
                ("UPDATE transactions SET category_id = %s WHERE category_id = %s AND user_id = %s",
                 (replacement["id"], category_id, user_id)),
                ("DELETE FROM categories WHERE id = %s AND user_id = %s", (category_id, user_id)),
            ])
        else:
            db.execute("DELETE FROM categories WHERE id = %s AND user_id = %s", (category_id, user_id))
        flash("Category deleted.", "info")
        return redirect(url_for("categories.list_categories"))
    return render_template("category_delete.html", category=category, used=used,
                           alternatives=alternatives)
