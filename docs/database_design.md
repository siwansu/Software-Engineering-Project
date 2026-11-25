# Database design

Database `expense_tracker` (InnoDB, utf8mb4). Money columns use `DECIMAL(12,2)`.

| Table | Purpose | Key relationships |
|---|---|---|
| users | accounts, hashed password | – |
| user_settings | currency, theme, notification preferences | user_id → users (CASCADE) |
| default_categories | template copied to each new user | – |
| categories | per-user income/expense categories | user_id → users (CASCADE) |
| transactions | income and expenses | user_id → users, category_id → categories (RESTRICT) |
| notifications | alerts, `is_read`, `dedupe_key` | user_id |

## Design decisions
- **No duplicate notifications:** `UNIQUE (user_id, dedupe_key)`.
- **Safe category deletion:** `ON DELETE RESTRICT` on transactions; the app moves records to a replacement category inside a database transaction first.
- **Account deletion:** transactions are deleted first, then the user row; the remaining tables are removed by `ON DELETE CASCADE`.
- **Indexes** on `(user_id, transaction_date)`, `(user_id, category_id)`, and other frequent look-ups.
- Every query that reads or changes user data includes `user_id` in its `WHERE` clause.
