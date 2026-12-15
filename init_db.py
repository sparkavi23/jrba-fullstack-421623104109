
"""
Initialize the Aadukalam Sports Arena SQLite database.
Creates and verifies users, courts, and bookings tables.
"""

import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "jrba.db")


def init_db():
    os.makedirs(BASE_DIR, exist_ok=True)

    conn = sqlite3.connect(DATABASE)

    try:
        conn.execute("PRAGMA foreign_keys = ON")

        conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'customer'
                CHECK (role IN ('customer', 'staff'))
        );

        CREATE TABLE IF NOT EXISTS courts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            sport TEXT NOT NULL,
            price_per_hour REAL NOT NULL CHECK (price_per_hour >= 0),
            is_active INTEGER NOT NULL DEFAULT 1
                CHECK (is_active IN (0, 1))
        );

        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            court_id INTEGER NOT NULL,
            play_date TEXT NOT NULL,
            start_hour INTEGER NOT NULL CHECK (start_hour BETWEEN 6 AND 21),
            hours INTEGER NOT NULL CHECK (hours BETWEEN 1 AND 3),
            amount REAL NOT NULL CHECK (amount >= 0),
            status TEXT NOT NULL DEFAULT 'booked'
                CHECK (status IN ('booked', 'cancelled')),
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (court_id) REFERENCES courts(id)
        );

        CREATE INDEX IF NOT EXISTS idx_users_email
            ON users(email);

        CREATE INDEX IF NOT EXISTS idx_bookings_court_date
            ON bookings(court_id, play_date, status);

        CREATE INDEX IF NOT EXISTS idx_bookings_user
            ON bookings(user_id);
        """)

        # Insert default court if it does not already exist.
        conn.execute("""
            INSERT OR IGNORE INTO courts
                (name, sport, price_per_hour, is_active)
            VALUES (?, ?, ?, 1)
        """, ("Turf A (5-a-side)", "Football", 1200))

        # Verify required tables.
        tables = conn.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
        """).fetchall()

        table_names = {row[0] for row in tables}

        required_tables = {
            "users",
            "courts",
            "bookings"
        }

        missing_tables = required_tables - table_names

        if missing_tables:
            raise RuntimeError(
                f"Missing database tables: {missing_tables}"
            )

        conn.commit()

        print("======================================")
        print("DATABASE INITIALIZED SUCCESSFULLY")
        print("Database path:", DATABASE)
        print("Tables found:", sorted(table_names))
        print("Default court verified.")
        print("======================================")

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
