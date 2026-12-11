"""View and manage notifications stored in MySQL."""
from flask import (Blueprint, abort, flash, redirect, render_template, url_for)

import db
from utils import current_user_id, login_required

notifications_bp = Blueprint("notifications", __name__, url_prefix="/notifications")


@notifications_bp.route("/")
@login_required
def list_notifications():
    rows = db.query_all(
        "SELECT * FROM notifications WHERE user_id = %s ORDER BY created_at DESC, id DESC LIMIT 100",
        (current_user_id(),))
    return render_template("notifications.html", notifications=rows)


@notifications_bp.route("/<int:notification_id>/read", methods=["POST"])
@login_required
def mark_read(notification_id):
    user_id = current_user_id()
    row = db.query_one("SELECT id FROM notifications WHERE id = %s AND user_id = %s",
                       (notification_id, user_id))
    if row is None:
        abort(404)
    db.execute("UPDATE notifications SET is_read = 1 WHERE id = %s AND user_id = %s",
               (notification_id, user_id))
    return redirect(url_for("notifications.list_notifications"))


@notifications_bp.route("/read-all", methods=["POST"])
@login_required
def mark_all_read():
    db.execute("UPDATE notifications SET is_read = 1 WHERE user_id = %s", (current_user_id(),))
    flash("All notifications marked as read.", "success")
    return redirect(url_for("notifications.list_notifications"))


@notifications_bp.route("/<int:notification_id>/delete", methods=["POST"])
@login_required
def delete_notification(notification_id):
    user_id = current_user_id()
    row = db.query_one("SELECT id FROM notifications WHERE id = %s AND user_id = %s",
                       (notification_id, user_id))
    if row is None:
        abort(404)
    db.execute("DELETE FROM notifications WHERE id = %s AND user_id = %s", (notification_id, user_id))
    flash("Notification deleted.", "info")
    return redirect(url_for("notifications.list_notifications"))
