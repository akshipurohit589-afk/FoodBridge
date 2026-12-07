# FoodBridge - Viva Questions & Answers

### 1. What is FoodBridge and what problem does it solve?
**Answer:** FoodBridge is a web application that connects food donors (such as restaurants, events, and households) with receivers (such as NGOs and shelters) so surplus edible food is shared before it expires, reducing food waste and helping communities in need.

### 2. Why did you choose Flask for the backend?
**Answer:** Flask is a lightweight, beginner-friendly Python web framework. It gives us full control over routing, templates (Jinja2), session management, and database integration without hiding how web requests and responses work.

### 3. Why did you use SQLite instead of MySQL or PostgreSQL?
**Answer:** SQLite is built directly into Python's standard library (`sqlite3`), requires zero separate server setup, stores the entire database in a single file (`foodbridge.db`), and still supports foreign keys, constraints, and ACID transactions—making it ideal for a college mini project.

### 4. What are the three tables in your database and how are they related?
**Answer:** The three tables are `users`, `donations`, and `claims`.
- `donations.donor_id` has a foreign key referencing `users.id`.
- `claims.donation_id` has a foreign key referencing `donations.id` (with a `UNIQUE` constraint).
- `claims.receiver_id` has a foreign key referencing `users.id`.

### 5. How do you prevent two receivers from claiming the same food donation at the exact same time?
**Answer:** We wrap the claim operation in a SQLite `BEGIN IMMEDIATE` transaction in `claim_donation_transaction()`. This acquires a write lock immediately, checks that `status == 'available'` and the deadline has not passed, updates `status = 'claimed' WHERE id = ? AND status = 'available'`, and inserts into `claims` (which also has a `UNIQUE` constraint on `donation_id`).

### 6. How are user passwords stored safely in the database?
**Answer:** Passwords are never stored in plain text. During registration, `werkzeug.security.generate_password_hash()` hashes the password with a random salt. During login, `check_password_hash()` verifies the entered password against the stored hash.

### 7. What are parameterized SQL queries and why are they important?
**Answer:** Parameterized queries use `?` placeholders in SQL statements (for example, `SELECT * FROM users WHERE email = ?`) instead of string formatting. This ensures user input is treated strictly as data and protects the application from SQL injection attacks.

### 8. How does role-based access control work in FoodBridge?
**Answer:** When a user logs in, their `user_id` and `user_role` (`donor` or `receiver`) are stored in the Flask `session`. Custom decorators (`@login_required` and `@role_required`) protect routes so donors cannot claim food and receivers cannot add donations or mark items collected.

### 9. How do you ensure expired food cannot be claimed?
**Answer:** There are two checks:
1. When listing available food (`get_available_donations()`), the SQL query filters `deadline >= current_timestamp()`.
2. Inside `claim_donation_transaction()`, the backend checks `donation["deadline"] < now_str` and rolls back with an error message if the deadline has passed.

### 10. Who is allowed to mark a food donation as collected?
**Answer:** Only the donor who originally created that donation can mark it as collected, and only after a receiver has claimed it (`status == 'claimed'`). The `mark_donation_collected()` function verifies `donation["donor_id"] == donor_id`.

### 11. What happens to a donation once it is claimed?
**Answer:** Its `status` changes from `'available'` to `'claimed'` and a record is inserted into the `claims` table. Because `/available-food` only queries `status = 'available'`, claimed donations immediately disappear from the available listings.

### 12. What is the purpose of `base.html` in the `templates/` folder?
**Answer:** `base.html` is a Jinja2 parent template containing the shared HTML `<head>`, Bootstrap 5 CSS/JS links, responsive navbar, flash message alerts, and footer. All other templates extend `base.html` using `{% extends "base.html" %}` to avoid duplicating layout code.

### 13. How does Flask's `flash()` function work?
**Answer:** `flash(message, category)` temporarily stores a one-time notification in the user's session (such as `"success"` or `"danger"`). On the next rendered page, `get_flashed_messages(with_categories=true)` displays it inside a dismissible Bootstrap alert.

### 14. Why is `PRAGMA foreign_keys = ON;` used in `database.py`?
**Answer:** In SQLite, foreign key enforcement is disabled by default for backward compatibility. Executing `PRAGMA foreign_keys = ON;` on every connection ensures invalid `donor_id`, `receiver_id`, or `donation_id` references are rejected by the database.

### 15. What happens when `app.py` starts for the first time without `foodbridge.db`?
**Answer:** `create_app()` automatically calls `database.init_db()`, which creates `foodbridge.db` and executes `CREATE TABLE IF NOT EXISTS` for `users`, `donations`, and `claims` so the app works immediately out of the box.

### 16. How did you test the project?
**Answer:** We tested all core workflows using automated HTTP/client tests and live server checks: user registration and login, adding donations as a donor, searching and claiming as a receiver, marking donations as collected, blocking expired food claims, rejecting duplicate claims, and verifying unauthorized role access redirects with error messages.
