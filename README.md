# SpendWise – Expense Tracker (Flask + MySQL)

A personal finance web application written in **Python (Flask)** with a **MySQL** database (XAMPP).
Built as a second-year BSc Computer Science project.

## Objective
Let a user record income and expenses and understand their
spending through reports and charts – with each user only ever seeing their own data.

## Features
- Register, log in, log out (hashed passwords, sessions, CSRF protection), profile, change password, delete account
- Dashboard: totals, balance, monthly spending/savings, recent transactions, notifications
- Transactions: add, edit, delete, search, filter (type / category / dates), sort, pagination
- Categories: create, edit, delete (with safe re-assignment when in use), icons and colours
- Reports: monthly, annual and custom ranges, category filter, Chart.js charts
- Notifications (stored in MySQL), dark mode (saved), currency symbol (GBP, USD, EUR, INR)

## Technologies
Python 3, Flask, Flask-WTF / WTForms, mysql-connector-python, Werkzeug password hashing,
MySQL via XAMPP, Bootstrap 5, Bootstrap Icons, Chart.js, pytest.

## Project structure
```
app.py            create_app(), blueprints registered, error pages
config.py         settings read from environment / .env
db.py             database helpers (parameterised queries, transactions)
utils.py          login_required, validation helpers, notifications,
                  calculations: totals
forms.py          WTForms classes
routes/           one Blueprint per feature (account.py holds profile + settings,
                  reports.py also builds the report numbers)
templates/ static/ database/ tests/ docs/
```

## Installation on Windows (VS Code + XAMPP)
1. **Python** – install Python 3.10+ from python.org (tick *Add Python to PATH*).
2. **VS Code** – install from code.visualstudio.com and add the *Python* extension.
3. **XAMPP** – install from apachefriends.org.
4. **Start MySQL** – open the XAMPP Control Panel and click *Start* next to **MySQL** (Apache is not needed).
5. **phpMyAdmin** – click *Admin* next to MySQL, or open http://localhost/phpmyadmin (needs Apache running for this page only).
6. **Create the database & 7. import** – in phpMyAdmin choose **Import**, select `database/expense_tracker.sql`, click **Go**.
   (The file creates the `expense_tracker` database itself.)
8. **Virtual environment** – in the VS Code terminal, inside the project folder:
   ```
   python -m venv venv
   venv\Scripts\activate
   ```
9. **Install requirements** – `pip install -r requirements.txt`
10. **Configure credentials** – copy `.env.example` to `.env` and edit it. XAMPP's default is user `root` with an empty password.
    Set `SECRET_KEY` to a long random string.
11. **Run** – `python app.py`
12. **Open** http://127.0.0.1:5000 and register an account.

## Testing
The tests use a separate database `expense_tracker_test`, created automatically from the SQL file
(your real data is not touched). With MySQL running:
```
python -m pytest -q
```
See `docs/testing.md` for what is covered and what has **not** been tested.

## Limitations
- **No exchange rates.** Currency only changes the displayed symbol; amounts are never converted.
- Charts and Bootstrap load from a CDN, so an internet connection is needed in the browser.
- Notifications are created when the app runs checks (adding a transaction, opening the dashboard); no email is sent.
- Account passwords cannot be reset by email (no email service is configured).
- The interface has been rendered and tested through Flask's test client and plain HTTP requests, but it was **not** opened in a real browser, so visual layout and JavaScript behaviour (dark-mode toggle, charts, category filtering on the form, confirm dialogs) are untested.
