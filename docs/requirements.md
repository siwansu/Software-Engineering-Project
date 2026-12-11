# Requirements

Developed with a simple Agile approach: small stages, each ending with a working application.

| Sprint | Goal |
|---|---|
| 1 | Foundation: config, database, authentication, base layout |
| 2 | Dashboard, transactions, categories |
| 3 | Reports, charts |
| 4 | Notifications, settings |
| 5 | Tests and documentation |

## Functional requirements (user stories)
- As a visitor I can register and log in so my data is private.
- As a user I can add, edit, delete, search, filter and sort transactions.
- As a user I can manage categories with icons and colours.
- As a user I can view monthly, annual and custom reports.
- As a user I can read notifications.
- As a user I can choose a currency symbol, theme and notification preferences, and delete my account.

## Non-functional requirements
- Security: hashed passwords, CSRF tokens, parameterised SQL, ownership checks on every query, safe error pages.
- Maintainability: Flask Blueprints, business logic in `utils.py` and `routes/reports.py`.
- Runs locally on Windows with XAMPP MySQL at http://127.0.0.1:5000.
