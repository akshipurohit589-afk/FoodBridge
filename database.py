"""
database.py - SQLite database setup and helper functions for FoodBridge.

Contains three tables:
1. users     - Stores registered donors and receivers.
2. donations - Stores food donations posted by donors.
3. claims    - Stores food claims made by receivers.
"""

import os
import sqlite3
from datetime import datetime

# Store the SQLite database file in the project root folder
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, "foodbridge.db")


def get_db_connection(db_path=None):
    """
    Create and return a SQLite connection with row_factory enabled
    so query results can be accessed by column name like dictionaries.
    """
    target_path = db_path or DATABASE_PATH
    conn = sqlite3.connect(target_path, timeout=10)
    conn.row_factory = sqlite3.Row
    # Enforce foreign key constraints in SQLite
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path=None):
    """
    Automatically initialize the SQLite database and create tables
    if they do not already exist.
    """
    conn = get_db_connection(db_path)
    try:
        cursor = conn.cursor()

        # 1. Users table (donors and receivers)
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('donor', 'receiver')),
                phone TEXT NOT NULL,
                address TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )

        # 2. Donations table (food items listed by donors)
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS donations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                donor_id INTEGER NOT NULL,
                food_name TEXT NOT NULL,
                category TEXT NOT NULL,
                quantity TEXT NOT NULL,
                description TEXT NOT NULL,
                pickup_address TEXT NOT NULL,
                deadline TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'available'
                    CHECK(status IN ('available', 'claimed', 'collected')),
                created_at TEXT NOT NULL,
                FOREIGN KEY (donor_id) REFERENCES users(id) ON DELETE CASCADE
            );
            """
        )

        # 3. Claims table (records which receiver claimed which donation)
        # UNIQUE on donation_id guarantees one donation can only be claimed once.
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS claims (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                donation_id INTEGER UNIQUE NOT NULL,
                receiver_id INTEGER NOT NULL,
                claimed_at TEXT NOT NULL,
                collected_at TEXT,
                FOREIGN KEY (donation_id) REFERENCES donations(id) ON DELETE CASCADE,
                FOREIGN KEY (receiver_id) REFERENCES users(id) ON DELETE CASCADE
            );
            """
        )

        conn.commit()
    finally:
        conn.close()


def current_timestamp():
    """Return current local date and time formatted as YYYY-MM-DD HH:MM."""
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def parse_deadline(deadline_str):
    """
    Parse a deadline string (from HTML datetime-local or standard format)
    and return a datetime object, or None if invalid.
    """
    if not deadline_str:
        return None
    cleaned = deadline_str.strip()
    for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(cleaned, fmt)
        except ValueError:
            continue
    return None


def create_user(name, email, password_hash, role, phone, address, db_path=None):
    """Insert a new user into the users table and return the new user ID."""
    conn = get_db_connection(db_path)
    try:
        cursor = conn.execute(
            """
            INSERT INTO users (name, email, password_hash, role, phone, address, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (name, email.lower().strip(), password_hash, role, phone, address, current_timestamp()),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_user_by_email(email, db_path=None):
    """Fetch a single user record by email address."""
    conn = get_db_connection(db_path)
    try:
        return conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email.lower().strip(),),
        ).fetchone()
    finally:
        conn.close()


def get_user_by_id(user_id, db_path=None):
    """Fetch a single user record by ID."""
    conn = get_db_connection(db_path)
    try:
        return conn.execute(
            "SELECT * FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    finally:
        conn.close()


def create_donation(donor_id, food_name, category, quantity, description, pickup_address, deadline, db_path=None):
    """Create a new food donation listing and return its ID."""
    conn = get_db_connection(db_path)
    try:
        cursor = conn.execute(
            """
            INSERT INTO donations (
                donor_id, food_name, category, quantity,
                description, pickup_address, deadline, status, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, 'available', ?)
            """,
            (
                donor_id,
                food_name,
                category,
                quantity,
                description,
                pickup_address,
                deadline,
                current_timestamp(),
            ),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_available_donations(search_query="", category="", db_path=None):
    """
    Return all donations that are currently 'available' and NOT expired,
    optionally filtered by food name search and category.
    """
    now_str = current_timestamp()
    conn = get_db_connection(db_path)
    try:
        sql = """
            SELECT d.*, u.name AS donor_name, u.phone AS donor_phone
            FROM donations d
            JOIN users u ON d.donor_id = u.id
            WHERE d.status = 'available'
              AND d.deadline >= ?
        """
        params = [now_str]

        if search_query and search_query.strip():
            sql += " AND (LOWER(d.food_name) LIKE ? OR LOWER(d.description) LIKE ?)"
            term = f"%{search_query.strip().lower()}%"
            params.extend([term, term])

        if category and category.strip() and category.strip().lower() != "all":
            sql += " AND d.category = ?"
            params.append(category.strip())

        sql += " ORDER BY d.deadline ASC, d.id DESC"
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def get_donor_donations(donor_id, status_filter="all", db_path=None):
    """
    Return all donations posted by a specific donor, along with claim/receiver info
    if the donation has been claimed or collected.
    """
    conn = get_db_connection(db_path)
    try:
        sql = """
            SELECT d.*,
                   c.claimed_at,
                   c.collected_at,
                   r.name AS receiver_name,
                   r.phone AS receiver_phone,
                   r.address AS receiver_address
            FROM donations d
            LEFT JOIN claims c ON d.id = c.donation_id
            LEFT JOIN users r ON c.receiver_id = r.id
            WHERE d.donor_id = ?
        """
        params = [donor_id]
        now_str = current_timestamp()

        if status_filter == "available":
            sql += " AND d.status = 'available' AND d.deadline >= ?"
            params.append(now_str)
        elif status_filter == "expired":
            sql += " AND d.status = 'available' AND d.deadline < ?"
            params.append(now_str)
        elif status_filter in ("claimed", "collected"):
            sql += " AND d.status = ?"
            params.append(status_filter)

        sql += " ORDER BY d.id DESC"
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def get_receiver_claims(receiver_id, db_path=None):
    """Return all donations claimed by a specific receiver."""
    conn = get_db_connection(db_path)
    try:
        return conn.execute(
            """
            SELECT d.*,
                   c.id AS claim_id,
                   c.claimed_at,
                   c.collected_at,
                   u.name AS donor_name,
                   u.phone AS donor_phone
            FROM claims c
            JOIN donations d ON c.donation_id = d.id
            JOIN users u ON d.donor_id = u.id
            WHERE c.receiver_id = ?
            ORDER BY c.id DESC
            """,
            (receiver_id,),
        ).fetchall()
    finally:
        conn.close()


def claim_donation_transaction(donation_id, receiver_id, db_path=None):
    """
    Claim a food donation inside an atomic SQLite transaction (BEGIN IMMEDIATE).

    Prevents race conditions so two receivers cannot claim the same donation
    at the same time. Checks existence, status, and expiration before updating.

    Returns:
        tuple (success: bool, message: str)
    """
    conn = get_db_connection(db_path)
    try:
        # Acquire a write lock right away so concurrent claims wait safely
        conn.isolation_level = None
        conn.execute("BEGIN IMMEDIATE")

        donation = conn.execute(
            "SELECT * FROM donations WHERE id = ?",
            (donation_id,),
        ).fetchone()

        if donation is None:
            conn.execute("ROLLBACK")
            return False, "Food donation not found."

        if donation["status"] != "available":
            conn.execute("ROLLBACK")
            return False, "This food donation has already been claimed."

        now_str = current_timestamp()
        if donation["deadline"] < now_str:
            conn.execute("ROLLBACK")
            return False, "This food donation has expired and cannot be claimed."

        # Update donation status only if it is still available
        update_cursor = conn.execute(
            """
            UPDATE donations
            SET status = 'claimed'
            WHERE id = ? AND status = 'available'
            """,
            (donation_id,),
        )

        if update_cursor.rowcount != 1:
            conn.execute("ROLLBACK")
            return False, "This food donation was just claimed by another receiver."

        # Record the claim
        conn.execute(
            """
            INSERT INTO claims (donation_id, receiver_id, claimed_at)
            VALUES (?, ?, ?)
            """,
            (donation_id, receiver_id, now_str),
        )

        conn.execute("COMMIT")
        return True, f"You have successfully claimed '{donation['food_name']}'!"

    except sqlite3.IntegrityError:
        conn.execute("ROLLBACK")
        return False, "This food donation has already been claimed."
    except Exception:
        conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def mark_donation_collected(donation_id, donor_id, db_path=None):
    """
    Mark a claimed donation as 'collected'.
    Only the donor who created the donation can mark it collected.

    Returns:
        tuple (success: bool, message: str)
    """
    conn = get_db_connection(db_path)
    try:
        conn.isolation_level = None
        conn.execute("BEGIN IMMEDIATE")

        donation = conn.execute(
            "SELECT * FROM donations WHERE id = ?",
            (donation_id,),
        ).fetchone()

        if donation is None:
            conn.execute("ROLLBACK")
            return False, "Donation not found."

        if donation["donor_id"] != donor_id:
            conn.execute("ROLLBACK")
            return False, "Unauthorized: Only the donor who created this donation can mark it collected."

        if donation["status"] == "collected":
            conn.execute("ROLLBACK")
            return False, "This donation is already marked as collected."

        if donation["status"] != "claimed":
            conn.execute("ROLLBACK")
            return False, "Only claimed donations can be marked as collected."

        now_str = current_timestamp()
        conn.execute(
            "UPDATE donations SET status = 'collected' WHERE id = ?",
            (donation_id,),
        )
        conn.execute(
            "UPDATE claims SET collected_at = ? WHERE donation_id = ?",
            (now_str, donation_id),
        )

        conn.execute("COMMIT")
        return True, f"'{donation['food_name']}' has been marked as collected!"
    except Exception:
        conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def get_platform_stats(db_path=None):
    """Return overall statistics for the home page and about page."""
    now_str = current_timestamp()
    conn = get_db_connection(db_path)
    try:
        total_donations = conn.execute("SELECT COUNT(*) FROM donations").fetchone()[0]
        available_donations = conn.execute(
            "SELECT COUNT(*) FROM donations WHERE status = 'available' AND deadline >= ?",
            (now_str,),
        ).fetchone()[0]
        claimed_or_collected = conn.execute(
            "SELECT COUNT(*) FROM donations WHERE status IN ('claimed', 'collected')"
        ).fetchone()[0]
        collected_donations = conn.execute(
            "SELECT COUNT(*) FROM donations WHERE status = 'collected'"
        ).fetchone()[0]
        total_donors = conn.execute(
            "SELECT COUNT(*) FROM users WHERE role = 'donor'"
        ).fetchone()[0]
        total_receivers = conn.execute(
            "SELECT COUNT(*) FROM users WHERE role = 'receiver'"
        ).fetchone()[0]

        return {
            "total_donations": total_donations,
            "available_donations": available_donations,
            "claimed_or_collected": claimed_or_collected,
            "collected_donations": collected_donations,
            "total_donors": total_donors,
            "total_receivers": total_receivers,
        }
    finally:
        conn.close()


def get_donor_stats(donor_id, db_path=None):
    """Return summary counts for a specific donor."""
    now_str = current_timestamp()
    conn = get_db_connection(db_path)
    try:
        total = conn.execute(
            "SELECT COUNT(*) FROM donations WHERE donor_id = ?",
            (donor_id,),
        ).fetchone()[0]
        available = conn.execute(
            "SELECT COUNT(*) FROM donations WHERE donor_id = ? AND status = 'available' AND deadline >= ?",
            (donor_id, now_str),
        ).fetchone()[0]
        claimed = conn.execute(
            "SELECT COUNT(*) FROM donations WHERE donor_id = ? AND status = 'claimed'",
            (donor_id,),
        ).fetchone()[0]
        collected = conn.execute(
            "SELECT COUNT(*) FROM donations WHERE donor_id = ? AND status = 'collected'",
            (donor_id,),
        ).fetchone()[0]
        expired = conn.execute(
            "SELECT COUNT(*) FROM donations WHERE donor_id = ? AND status = 'available' AND deadline < ?",
            (donor_id, now_str),
        ).fetchone()[0]

        return {
            "total": total,
            "available": available,
            "claimed": claimed,
            "collected": collected,
            "expired": expired,
        }
    finally:
        conn.close()


def get_receiver_stats(receiver_id, db_path=None):
    """Return summary counts for a specific receiver."""
    now_str = current_timestamp()
    conn = get_db_connection(db_path)
    try:
        available_now = conn.execute(
            "SELECT COUNT(*) FROM donations WHERE status = 'available' AND deadline >= ?",
            (now_str,),
        ).fetchone()[0]
        total_claimed = conn.execute(
            "SELECT COUNT(*) FROM claims WHERE receiver_id = ?",
            (receiver_id,),
        ).fetchone()[0]
        pending_pickup = conn.execute(
            """
            SELECT COUNT(*)
            FROM claims c
            JOIN donations d ON c.donation_id = d.id
            WHERE c.receiver_id = ? AND d.status = 'claimed'
            """,
            (receiver_id,),
        ).fetchone()[0]
        collected = conn.execute(
            """
            SELECT COUNT(*)
            FROM claims c
            JOIN donations d ON c.donation_id = d.id
            WHERE c.receiver_id = ? AND d.status = 'collected'
            """,
            (receiver_id,),
        ).fetchone()[0]

        return {
            "available_now": available_now,
            "total_claimed": total_claimed,
            "pending_pickup": pending_pickup,
            "collected": collected,
        }
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    print(f"Database initialized successfully at: {DATABASE_PATH}")
