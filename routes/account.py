"""Account pages: profile, password, preferences and account deletion."""
from flask import (Blueprint, flash, jsonify, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

import db
from config import CURRENCIES
from forms import ChangePasswordForm, ProfileForm
from utils import (create_notification, current_user_id, get_user_settings,
                   login_required)

profile_bp = Blueprint("profile", __name__, url_prefix="/profile")
settings_bp = Blueprint("settings", __name__, url_prefix="/settings")


# ------------------------------------------------------------------
# Profile: name, email and password
# ------------------------------------------------------------------
@profile_bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    user_id = current_user_id()
    user = db.query_one("SELECT * FROM users WHERE id = %s", (user_id,))
    form = ProfileForm(obj=user)
    password_form = ChangePasswordForm()

    if form.submit.data and form.validate_on_submit():
        email = form.email.data.strip().lower()
        taken = db.query_one("SELECT id FROM users WHERE email = %s AND id <> %s", (email, user_id))
        if taken:
            form.email.errors.append("That email is already used by another account.")
        else:
            db.execute("UPDATE users SET name = %s, email = %s WHERE id = %s",
                       (form.name.data.strip(), email, user_id))
            session["user_name"] = form.name.data.strip()
            flash("Profile updated.", "success")
            return redirect(url_for("profile.index"))

    return render_template("profile.html", user=user, form=form, password_form=password_form)


@profile_bp.route("/password", methods=["POST"])
@login_required
def change_password():
    user_id = current_user_id()
    user = db.query_one("SELECT * FROM users WHERE id = %s", (user_id,))
    password_form = ChangePasswordForm()
    form = ProfileForm(obj=user)

    if password_form.validate_on_submit():
        if not check_password_hash(user["password_hash"], password_form.current_password.data):
            password_form.current_password.errors.append("Current password is incorrect.")
        else:
            db.execute("UPDATE users SET password_hash = %s WHERE id = %s",
                       (generate_password_hash(password_form.new_password.data), user_id))
            create_notification(user_id, "account", "Password changed",
                                "Your password was changed.", None)
            flash("Password changed.", "success")
            return redirect(url_for("profile.index"))
    return render_template("profile.html", user=user, form=form, password_form=password_form)


# ------------------------------------------------------------------
# Settings: currency, theme, notifications, delete account
# ------------------------------------------------------------------
@settings_bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    user_id = current_user_id()
    if request.method == "POST":
        currency = request.form.get("currency")
        theme = request.form.get("theme")
        if currency not in CURRENCIES or theme not in ("light", "dark"):
            flash("Please choose valid settings.", "danger")
        else:
            db.execute(
                "UPDATE user_settings SET currency = %s, theme = %s "
                "WHERE user_id = %s",
                (currency, theme, user_id))
            flash("Settings saved. Amounts are only displayed with the new symbol - "
                  "no exchange-rate conversion is applied.", "success")
            return redirect(url_for("settings.index"))
    return render_template("settings.html", settings=get_user_settings(user_id))


@settings_bp.route("/theme", methods=["POST"])
@login_required
def set_theme():
    """Called by the dark-mode button (JavaScript) to save the theme."""
    theme = request.form.get("theme")
    if theme not in ("light", "dark"):
        return jsonify({"ok": False}), 400
    db.execute("UPDATE user_settings SET theme = %s WHERE user_id = %s", (theme, current_user_id()))
    return jsonify({"ok": True})


@settings_bp.route("/delete-account", methods=["POST"])
@login_required
def delete_account():
    """Delete the account after the user types their password and the word DELETE."""
    user_id = current_user_id()
    user = db.query_one("SELECT * FROM users WHERE id = %s", (user_id,))
    password_ok = check_password_hash(user["password_hash"], request.form.get("password", ""))
    confirmed = request.form.get("confirm_text", "").strip() == "DELETE"
    if not (password_ok and confirmed):
        flash("Account not deleted: enter your password and type DELETE exactly.", "danger")
        return redirect(url_for("settings.index"))
    # Transactions are removed first (categories are protected by
    # ON DELETE RESTRICT while they are in use). Everything else is removed by the
    # ON DELETE CASCADE foreign keys when the user row is deleted. One database
    # transaction: either all of this happens or none of it.
    db.run_in_transaction([
        ("DELETE FROM transactions WHERE user_id = %s", (user_id,)),
        ("DELETE FROM users WHERE id = %s", (user_id,)),
    ])
    session.clear()
    flash("Your account and all its data have been deleted.", "info")
    return redirect(url_for("auth.login"))
