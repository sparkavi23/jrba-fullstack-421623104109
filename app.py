
"""
Aadukalam Sports Arena - Flask Backend
"""

import os
import sqlite3

from datetime import datetime
from flask import Flask, jsonify, request, session
from werkzeug.security import generate_password_hash, check_password_hash

from pricing import calculate_price
from init_db import init_db, DATABASE


# --------------------------------------------------
# FLASK CONFIGURATION
# --------------------------------------------------

app = Flask(
    __name__,
    static_folder="static",
    static_url_path=""
)

app.secret_key = os.environ.get(
    "SECRET_KEY",
    "jrba-development-secret-key"
)

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = (
    os.environ.get("RENDER") == "true"
)


# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

# Ensure tables exist before serving requests.
init_db()


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

def get_db_connection():
    conn = sqlite3.connect(DATABASE, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# --------------------------------------------------
# DATE VALIDATION
# --------------------------------------------------

def validate_date(play_date):
    if not isinstance(play_date, str):
        return False

    try:
        parsed_date = datetime.strptime(
            play_date, "%Y-%m-%d"
        )
        return parsed_date.strftime("%Y-%m-%d") == play_date

    except ValueError:
        return False


# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

@app.route("/", methods=["GET"])
def home():
    return app.send_static_file("index.html")


# --------------------------------------------------
# API 1: HEALTH CHECK
# --------------------------------------------------

@app.route("/api/health", methods=["GET"])
def health_check():
    conn = get_db_connection()

    try:
        tables = conn.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
        """).fetchall()

        table_names = {row["name"] for row in tables}

        required = {"users", "courts", "bookings"}
        database_ready = required.issubset(table_names)

        if not database_ready:
            return jsonify({
                "status": "error",
                "message": "Database tables are missing",
                "tables": sorted(table_names)
            }), 500

        return jsonify({
            "status": "success",
            "message": "JRBA API is running",
            "database": "connected",
            "tables": sorted(table_names)
        }), 200

    finally:
        conn.close()


# --------------------------------------------------
# API 2: GET ALL ACTIVE COURTS
# --------------------------------------------------

@app.route("/api/courts", methods=["GET"])
def get_courts():
    conn = get_db_connection()

    try:
        courts = conn.execute("""
            SELECT id, name, sport, price_per_hour, is_active
            FROM courts
            WHERE is_active = 1
            ORDER BY id
        """).fetchall()

        return jsonify({
            "status": "success",
            "courts": [dict(court) for court in courts]
        }), 200

    finally:
        conn.close()


# --------------------------------------------------
# API 3: GET PARTICULAR COURT
# --------------------------------------------------

@app.route("/api/courts/<int:court_id>", methods=["GET"])
def get_court(court_id):
    conn = get_db_connection()

    try:
        court = conn.execute("""
            SELECT id, name, sport, price_per_hour, is_active
            FROM courts
            WHERE id = ? AND is_active = 1
        """, (court_id,)).fetchone()

        if court is None:
            return jsonify({
                "status": "error",
                "message": "Court not found"
            }), 404

        return jsonify({
            "status": "success",
            "court": dict(court)
        }), 200

    finally:
        conn.close()


# --------------------------------------------------
# API 4: GET AVAILABLE COURT SLOTS
# --------------------------------------------------

@app.route("/api/courts/<int:court_id>/slots", methods=["GET"])
def get_court_slots(court_id):
    play_date = request.args.get("date")

    if not validate_date(play_date):
        return jsonify({
            "status": "error",
            "message": "Provide a valid date in YYYY-MM-DD format"
        }), 400

    conn = get_db_connection()

    try:
        court = conn.execute("""
            SELECT id
            FROM courts
            WHERE id = ? AND is_active = 1
        """, (court_id,)).fetchone()

        if court is None:
            return jsonify({
                "status": "error",
                "message": "Court not found"
            }), 404

        bookings = conn.execute("""
            SELECT start_hour, hours
            FROM bookings
            WHERE court_id = ?
              AND play_date = ?
              AND status = 'booked'
        """, (court_id, play_date)).fetchall()

        slots = []

        for hour in range(6, 22):
            available = True

            for booking in bookings:
                booked_start = booking["start_hour"]
                booked_end = booked_start + booking["hours"]

                if booked_start < hour + 1 and booked_end > hour:
                    available = False
                    break

            slots.append({
                "start_hour": hour,
                "start_time": f"{hour:02d}:00",
                "end_time": f"{hour + 1:02d}:00",
                "available": available
            })

        return jsonify({
            "status": "success",
            "court_id": court_id,
            "date": play_date,
            "slots": slots
        }), 200

    finally:
        conn.close()


# --------------------------------------------------
# API 5: USER REGISTRATION
# --------------------------------------------------

@app.route("/api/register", methods=["POST"])
def register():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "status": "error",
            "message": "Please provide registration details"
        }), 400

    name = data.get("name")
    email = data.get("email")
    password = data.get("password")

    if not all(
        isinstance(value, str)
        for value in [name, email, password]
    ):
        return jsonify({
            "status": "error",
            "message": "Name, email and password are required"
        }), 400

    name = name.strip()
    email = email.strip().lower()

    if not name or not email or not password:
        return jsonify({
            "status": "error",
            "message": "All fields are required"
        }), 400

    if "@" not in email or "." not in email.split("@")[-1]:
        return jsonify({
            "status": "error",
            "message": "Invalid email address"
        }), 400

    if len(password) < 8:
        return jsonify({
            "status": "error",
            "message": "Password must contain at least 8 characters"
        }), 400

    password_hash = generate_password_hash(password)

    conn = get_db_connection()

    try:
        cursor = conn.execute("""
            INSERT INTO users (name, email, password_hash, role)
            VALUES (?, ?, ?, 'customer')
        """, (name, email, password_hash))

        conn.commit()

        return jsonify({
            "status": "success",
            "message": "Registration successful",
            "user": {
                "id": cursor.lastrowid,
                "name": name,
                "email": email,
                "role": "customer"
            }
        }), 201

    except sqlite3.IntegrityError:
        return jsonify({
            "status": "error",
            "message": "Email already registered"
        }), 409

    except sqlite3.Error:
        app.logger.exception("Registration database error")
        return jsonify({
            "status": "error",
            "message": "Database error during registration"
        }), 500

    finally:
        conn.close()


# --------------------------------------------------
# API 6: USER LOGIN
# --------------------------------------------------

@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "status": "error",
            "message": "Please provide login details"
        }), 400

    email = data.get("email")
    password = data.get("password")

    if not isinstance(email, str) or not isinstance(password, str):
        return jsonify({
            "status": "error",
            "message": "Email and password are required"
        }), 400

    conn = get_db_connection()

    try:
        user = conn.execute("""
            SELECT id, name, email, password_hash, role
            FROM users
            WHERE email = ?
        """, (email.strip().lower(),)).fetchone()

        if user is None or not check_password_hash(
            user["password_hash"], password
        ):
            return jsonify({
                "status": "error",
                "message": "Invalid email or password"
            }), 401

        session.clear()
        session["user_id"] = user["id"]

        return jsonify({
            "status": "success",
            "message": "Login successful",
            "user": {
                "id": user["id"],
                "name": user["name"],
                "email": user["email"],
                "role": user["role"]
            }
        }), 200

    finally:
        conn.close()


# --------------------------------------------------
# API 7: GET CURRENT USER
# --------------------------------------------------

@app.route("/api/me", methods=["GET"])
def get_current_user():
    if "user_id" not in session:
        return jsonify({
            "status": "error",
            "message": "Please login first"
        }), 401

    conn = get_db_connection()

    try:
        user = conn.execute("""
            SELECT id, name, email, role
            FROM users
            WHERE id = ?
        """, (session["user_id"],)).fetchone()

        if user is None:
            session.clear()

            return jsonify({
                "status": "error",
                "message": "User not found"
            }), 401

        return jsonify({
            "status": "success",
            "user": dict(user)
        }), 200

    finally:
        conn.close()


# --------------------------------------------------
# API 8: USER LOGOUT
# --------------------------------------------------

@app.route("/api/logout", methods=["POST"])
def logout():
    if "user_id" not in session:
        return jsonify({
            "status": "error",
            "message": "Please login first"
        }), 401

    session.clear()

    return jsonify({
        "status": "success",
        "message": "Logout successful"
    }), 200


# --------------------------------------------------
# API 9: PRICE QUOTE
# --------------------------------------------------

@app.route("/api/quote", methods=["POST"])
def get_quote():
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "status": "error",
            "message": "Please provide quote details"
        }), 400

    court_id = data.get("court_id")
    play_date = data.get("date")
    start_hour = data.get("start_hour")
    hours = data.get("hours")

    if (
        isinstance(court_id, bool) or not isinstance(court_id, int)
        or isinstance(start_hour, bool) or not isinstance(start_hour, int)
        or isinstance(hours, bool) or not isinstance(hours, int)
        or not validate_date(play_date)
    ):
        return jsonify({
            "status": "error",
            "message": "Invalid booking details"
        }), 400

    if not 6 <= start_hour <= 21:
        return jsonify({
            "status": "error",
            "message": "Start hour must be between 6 and 21"
        }), 400

    if not 1 <= hours <= 3 or start_hour + hours > 22:
        return jsonify({
            "status": "error",
            "message": "Invalid booking duration"
        }), 400

    conn = get_db_connection()

    try:
        court = conn.execute("""
            SELECT id, name, price_per_hour
            FROM courts
            WHERE id = ? AND is_active = 1
        """, (court_id,)).fetchone()

        if court is None:
            return jsonify({
                "status": "error",
                "message": "Court not found or inactive"
            }), 404

        price_details = calculate_price(
            court["price_per_hour"],
            play_date,
            start_hour,
            hours
        )

        return jsonify({
            "status": "success",
            "court": court["name"],
            "date": play_date,
            "start_hour": start_hour,
            "hours": hours,
            "price_details": price_details
        }), 200

    except ValueError as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400

    finally:
        conn.close()


# --------------------------------------------------
# API 10: CREATE BOOKING
# --------------------------------------------------

@app.route("/api/bookings", methods=["POST"])
def create_booking():
    if "user_id" not in session:
        return jsonify({
            "status": "error",
            "message": "Please login first"
        }), 401

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "status": "error",
            "message": "Please provide booking details"
        }), 400

    court_id = data.get("court_id")
    play_date = data.get("date")
    start_hour = data.get("start_hour")
    hours = data.get("hours")

    if (
        isinstance(court_id, bool) or not isinstance(court_id, int)
        or isinstance(start_hour, bool) or not isinstance(start_hour, int)
        or isinstance(hours, bool) or not isinstance(hours, int)
        or not validate_date(play_date)
    ):
        return jsonify({
            "status": "error",
            "message": "Invalid booking details"
        }), 400

    if not 6 <= start_hour <= 21:
        return jsonify({
            "status": "error",
            "message": "Start hour must be between 06:00 and 21:00"
        }), 400

    if not 1 <= hours <= 3 or start_hour + hours > 22:
        return jsonify({
            "status": "error",
            "message": "Booking must be 1 to 3 hours and end by 22:00"
        }), 400

    conn = get_db_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        court = conn.execute("""
            SELECT id, name, price_per_hour
            FROM courts
            WHERE id = ? AND is_active = 1
        """, (court_id,)).fetchone()

        if court is None:
            conn.rollback()

            return jsonify({
                "status": "error",
                "message": "Court not found or inactive"
            }), 404

        conflict = conn.execute("""
            SELECT id
            FROM bookings
            WHERE court_id = ?
              AND play_date = ?
              AND status = 'booked'
              AND start_hour < ?
              AND start_hour + hours > ?
            LIMIT 1
        """, (
            court_id,
            play_date,
            start_hour + hours,
            start_hour
        )).fetchone()

        if conflict:
            conn.rollback()

            return jsonify({
                "status": "error",
                "message": "This time slot is already booked"
            }), 409

        price_details = calculate_price(
            court["price_per_hour"],
            play_date,
            start_hour,
            hours
        )

        cursor = conn.execute("""
            INSERT INTO bookings
            (user_id, court_id, play_date, start_hour, hours, amount, status)
            VALUES (?, ?, ?, ?, ?, ?, 'booked')
        """, (
            session["user_id"],
            court_id,
            play_date,
            start_hour,
            hours,
            price_details["total"]
        ))

        booking_id = cursor.lastrowid
        conn.commit()

        return jsonify({
            "status": "success",
            "message": "Booking created successfully",
            "booking": {
                "id": booking_id,
                "court_id": court_id,
                "court": court["name"],
                "date": play_date,
                "start_hour": start_hour,
                "hours": hours,
                "amount": price_details["total"],
                "status": "booked"
            },
            "price_details": price_details
        }), 201

    except ValueError as error:
        conn.rollback()

        return jsonify({
            "status": "error",
            "message": str(error)
        }), 400

    except sqlite3.Error:
        conn.rollback()
        app.logger.exception("Booking database error")

        return jsonify({
            "status": "error",
            "message": "Database error while creating booking"
        }), 500

    finally:
        conn.close()


# --------------------------------------------------
# API 11: GET BOOKING HISTORY
# --------------------------------------------------

@app.route("/api/bookings", methods=["GET"])
def get_bookings():
    if "user_id" not in session:
        return jsonify({
            "status": "error",
            "message": "Please login first"
        }), 401

    play_date = request.args.get("date")

    if play_date is not None and not validate_date(play_date):
        return jsonify({
            "status": "error",
            "message": "Invalid date format. Use YYYY-MM-DD"
        }), 400

    conn = get_db_connection()

    try:
        user = conn.execute("""
            SELECT id, role
            FROM users
            WHERE id = ?
        """, (session["user_id"],)).fetchone()

        if user is None:
            session.clear()

            return jsonify({
                "status": "error",
                "message": "User not found"
            }), 401

        if user["role"] == "staff":
            if not play_date:
                return jsonify({
                    "status": "error",
                    "message": "Staff must provide a date"
                }), 400

            bookings = conn.execute("""
                SELECT
                    b.id,
                    b.user_id,
                    u.name AS customer_name,
                    u.email AS customer_email,
                    b.court_id,
                    c.name AS court,
                    c.sport,
                    b.play_date,
                    b.start_hour,
                    b.hours,
                    b.amount,
                    b.status
                FROM bookings b
                JOIN users u ON b.user_id = u.id
                JOIN courts c ON b.court_id = c.id
                WHERE b.play_date = ?
                ORDER BY b.start_hour, b.id
            """, (play_date,)).fetchall()

        else:
            if play_date:
                bookings = conn.execute("""
                    SELECT
                        b.id,
                        b.court_id,
                        c.name AS court,
                        c.sport,
                        b.play_date,
                        b.start_hour,
                        b.hours,
                        b.amount,
                        b.status
                    FROM bookings b
                    JOIN courts c ON b.court_id = c.id
                    WHERE b.user_id = ?
                      AND b.play_date = ?
                    ORDER BY b.play_date DESC, b.start_hour
                """, (session["user_id"], play_date)).fetchall()

            else:
                bookings = conn.execute("""
                    SELECT
                        b.id,
                        b.court_id,
                        c.name AS court,
                        c.sport,
                        b.play_date,
                        b.start_hour,
                        b.hours,
                        b.amount,
                        b.status
                    FROM bookings b
                    JOIN courts c ON b.court_id = c.id
                    WHERE b.user_id = ?
                    ORDER BY b.play_date DESC, b.start_hour
                """, (session["user_id"],)).fetchall()

        return jsonify({
            "status": "success",
            "total_bookings": len(bookings),
            "bookings": [dict(booking) for booking in bookings]
        }), 200

    finally:
        conn.close()


# --------------------------------------------------
# API 12: CANCEL BOOKING
# --------------------------------------------------

@app.route("/api/bookings/<int:booking_id>/cancel", methods=["POST"])
def cancel_booking(booking_id):
    if "user_id" not in session:
        return jsonify({
            "status": "error",
            "message": "Please login first"
        }), 401

    conn = get_db_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        booking = conn.execute("""
            SELECT id, user_id, status
            FROM bookings
            WHERE id = ?
        """, (booking_id,)).fetchone()

        if booking is None:
            conn.rollback()

            return jsonify({
                "status": "error",
                "message": "Booking not found"
            }), 404

        if booking["user_id"] != session["user_id"]:
            conn.rollback()

            return jsonify({
                "status": "error",
                "message": "You cannot cancel another customer's booking"
            }), 403

        if booking["status"] == "cancelled":
            conn.rollback()

            return jsonify({
                "status": "error",
                "message": "This booking is already cancelled"
            }), 409

        conn.execute("""
            UPDATE bookings
            SET status = 'cancelled'
            WHERE id = ?
        """, (booking_id,))

        conn.commit()

        return jsonify({
            "status": "success",
            "message": "Booking cancelled successfully",
            "booking_id": booking_id,
            "status_of_booking": "cancelled"
        }), 200

    except sqlite3.Error:
        conn.rollback()
        app.logger.exception("Cancellation database error")

        return jsonify({
            "status": "error",
            "message": "Database error while cancelling booking"
        }), 500

    finally:
        conn.close()


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True)
