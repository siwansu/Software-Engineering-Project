"""Application configuration.

Secrets (database password, secret key) are read from environment variables
or from a local ".env" file, so they never appear in the source code.
"""
import os

from dotenv import load_dotenv

# Reads the ".env" file (if it exists) into environment variables
load_dotenv()


class Config:
    # Used to sign the session cookie and CSRF tokens
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")

    # Database settings (XAMPP defaults)
    DB_HOST = os.environ.get("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.environ.get("DB_PORT", "3306"))
    DB_USER = os.environ.get("DB_USER", "root")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
    DB_NAME = os.environ.get("DB_NAME", "expense_tracker")

    # Session cookie safety
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 8  # 8 hours

    # How many transactions to show per page
    PER_PAGE = 10


# Currencies the app supports. We store plain amounts and only change the
# symbol that is displayed (there is NO live exchange rate conversion).
CURRENCIES = {
    "GBP": "£",
    "USD": "$",
    "EUR": "€",
    "INR": "₹",
}

PAYMENT_METHODS = ["Cash", "Debit Card", "Credit Card", "Bank Transfer", "Mobile Payment", "Other"]

# Choices offered when creating categories (Bootstrap Icons names)
CATEGORY_ICONS = [
    "cart", "house", "car-front", "cup-hot", "lightning", "heart-pulse",
    "film", "bag", "book", "airplane", "wallet2", "cash-coin",
    "briefcase", "gift", "graph-up-arrow", "tag",
]
