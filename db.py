"""Database helper functions.

All SQL in this project uses %s placeholders (parameterised queries), so user
input is never pasted directly into an SQL string. This prevents SQL injection.
"""
import mysql.connector
from flask import current_app, g


def get_db():
    """Return the database connection for the current request.

    The connection is created the first time it is needed and stored in
    Flask's "g" object, so one request uses one connection.
    """
    if "db" not in g:
        g.db = mysql.connector.connect(
            host=current_app.config["DB_HOST"],
            port=current_app.config["DB_PORT"],
            user=current_app.config["DB_USER"],
            password=current_app.config["DB_PASSWORD"],
            database=current_app.config["DB_NAME"],
            charset="utf8mb4",
        )
    return g.db


def close_db(error=None):
    """Close the connection at the end of the request."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query_all(sql, params=()):
    """Run a SELECT and return a list of dictionaries."""
    cursor = get_db().cursor(dictionary=True)
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    cursor.close()
    return rows


def query_one(sql, params=()):
    """Run a SELECT and return the first row (or None)."""
    rows = query_all(sql, params)
    if rows:
        return rows[0]
    return None


def execute(sql, params=()):
    """Run INSERT / UPDATE / DELETE, commit, and return the new row id."""
    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute(sql, params)
        db.commit()
        return cursor.lastrowid
    except Exception:
        db.rollback()
        raise
    finally:
        cursor.close()


def run_in_transaction(steps):
    """Run several statements so they ALL succeed or ALL are undone.

    steps is a list of (sql, params) tuples.
    """
    db = get_db()
    cursor = db.cursor()
    try:
        for sql, params in steps:
            cursor.execute(sql, params)
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        cursor.close()
