"""Entry point of the Expense Tracker application.

Run with:  python app.py
Then open: http://127.0.0.1:5000
"""
from flask import Flask, g, render_template, session
from flask_wtf.csrf import CSRFProtect

import db
from config import CURRENCIES, Config
from utils import currency_symbol, format_money, get_user_settings

csrf = CSRFProtect()


def create_app(config_overrides=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if config_overrides:
        app.config.update(config_overrides)

    csrf.init_app(app)
    app.teardown_appcontext(db.close_db)

    # ---- Register blueprints (one per feature area) ----
    from routes.account import profile_bp, settings_bp
    from routes.auth import auth_bp
    from routes.categories import categories_bp
    from routes.dashboard import dashboard_bp
    from routes.notifications import notifications_bp
    from routes.reports import reports_bp
    from routes.transactions import transactions_bp

    for blueprint in (auth_bp, dashboard_bp, transactions_bp, categories_bp,
                      reports_bp, notifications_bp, settings_bp, profile_bp):
        app.register_blueprint(blueprint)

    # ---- Values available in every template ----
    @app.before_request
    def load_user_settings():
        g.currency_symbol = "£"
        g.theme = "light"
        g.unread_count = 0
        if "user_id" in session:
            try:
                settings = get_user_settings(session["user_id"])
                g.currency_symbol = currency_symbol(settings["currency"])
                g.theme = settings["theme"]
                row = db.query_one(
                    "SELECT COUNT(*) AS n FROM notifications WHERE user_id = %s AND is_read = 0",
                    (session["user_id"],))
                g.unread_count = row["n"]
            except Exception:
                app.logger.exception("Could not load user settings")

    @app.context_processor
    def inject_globals():
        return {
            "currency_symbol": g.get("currency_symbol", "£"),
            "theme": g.get("theme", "light"),
            "unread_count": g.get("unread_count", 0),
            "currencies": CURRENCIES,
            "user_name": session.get("user_name"),
        }

    app.add_template_filter(format_money, "money")

    # ---- Friendly error pages (never show raw database errors) ----
    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(error):
        return render_template("errors/500.html"), 500

    @app.errorhandler(Exception)
    def unexpected_error(error):
        # Let normal HTTP errors (like 400 or 403) keep their own handling
        from werkzeug.exceptions import HTTPException
        if isinstance(error, HTTPException):
            return error
        app.logger.exception("Unexpected error")
        return render_template("errors/500.html"), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
