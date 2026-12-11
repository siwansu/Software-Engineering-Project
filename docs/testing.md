# Testing

Run with MySQL started: `python -m pytest -q` (uses the separate `expense_tracker_test` database).

## Result of the last run
**26 tests passed, 0 failed** – run against a real MariaDB 10.11 server (the database engine XAMPP ships),
through Flask's test client. These were actually executed during development.

## What is covered
| Area | Tests |
|---|---|
| Registration (hashing, defaults, duplicate email, validation) | test_auth.py |
| Login, logout, invalid credentials | test_auth.py |
| Protected routes redirect to login (8 URLs) | test_auth.py |
| CSRF blocks a POST without a token | test_auth.py |
| Database errors show safe messages (no details leaked) | test_auth.py |
| Change password, delete account | test_auth.py |
| Transaction create / edit / delete | test_transactions.py |
| Invalid input (negative, zero, text, bad date, wrong category type, unknown category) | test_transactions.py |
| Search, filter, sort, pagination | test_transactions.py |
| **User data isolation** (view/edit/delete/category use) | test_transactions.py |
| Category deletion with replacement | test_transactions.py |
| Report totals, category filter, annual trend, empty data | test_reports.py |
| Dashboard numbers, notifications, settings | test_reports.py |

Separately, a smoke script rendered all pages (including edit pages and 404) with seeded data, and the
Flask server was started and answered `/login` and static files over real HTTP.

## NOT tested
- Nothing was opened in a real web browser: layout, responsive design, dark-mode toggle, Chart.js drawing,
  JavaScript category filtering and confirm dialogs are **untested**.
- Not run against Oracle MySQL or XAMPP on Windows itself (MariaDB was used; they are compatible but unverified here).
- No load, accessibility or penetration testing.
