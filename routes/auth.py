"""Registration, login and logout."""
import mysql.connector
from flask import (Blueprint, current_app, flash, redirect, render_template,
                   session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

import db
from forms import LoginForm, RegisterForm
from utils import create_default_categories, create_notification

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("dashboard.index"))

    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        existing = db.query_one("SELECT id FROM users WHERE email = %s", (email,))
        if existing:
            form.email.errors.append("An account with this email already exists.")
        else:
            try:
                # Never store the plain password - only the hash
                password_hash = generate_password_hash(form.password.data)
                user_id = db.execute(
                    "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
                    (form.name.data.strip(), email, password_hash))
                db.execute("INSERT INTO user_settings (user_id) VALUES (%s)", (user_id,))
                create_default_categories(user_id)
                create_notification(user_id, "account", "Welcome!",
                                    "Your account was created. Start by adding a transaction.",
                                    "welcome")
                flash("Account created. Please log in.", "success")
                return redirect(url_for("auth.login"))
            except mysql.connector.Error:
                current_app.logger.exception("Registration failed")
                flash("Sorry, we could not create your account. Please try again.", "danger")
    return render_template("register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard.index"))

    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = db.query_one("SELECT * FROM users WHERE email = %s", (email,))
        # Same message for "no such user" and "wrong password" (do not leak which)
        if user is None or not check_password_hash(user["password_hash"], form.password.data):
            flash("Invalid email or password.", "danger")
        else:
            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            session.permanent = True
            flash("Welcome back, {}!".format(user["name"]), "success")
            return redirect(url_for("dashboard.index"))
    return render_template("login.html", form=form)


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("dashboard.index"))
    return redirect(url_for("auth.login"))
