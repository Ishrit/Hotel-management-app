import os
from datetime import date
from functools import wraps

import psycopg2
from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from db import execute, get_connection, query

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")

ROOM_STATUSES = ["Available", "Occupied", "Maintenance"]
BOOKING_STATUSES = ["Pending", "Confirmed", "Completed", "Cancelled"]
PAYMENT_METHODS = ["Credit Card", "Debit Card", "Cash"]


def friendly_error(e):
    if isinstance(e, psycopg2.errors.UniqueViolation):
        return "That already exists (emails must be unique, and a booking can only be paid once)."
    if isinstance(e, psycopg2.errors.CheckViolation):
        return "That value isn't allowed (check dates, prices or rating)."
    if isinstance(e, psycopg2.errors.ForeignKeyViolation):
        return "That record is still linked to other records, so it can't be removed."
    return "Database error: " + str(e).split("\n")[0]


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "staff_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def create_booking(customer_id, staff_id, check_in, check_out, room_ids, status):
    conn = get_connection()
    try:
        with conn, conn.cursor() as cur:
            cur.execute("""
                SELECT r.RoomNumber
                FROM Reserves rs
                JOIN Booking b ON b.BookingID = rs.BookingID
                JOIN Room r ON r.RoomID = rs.RoomID
                WHERE rs.RoomID = ANY(%s::int[])
                  AND b.Status <> 'Cancelled'
                  AND b.CheckInDate < %s
                  AND b.CheckOutDate > %s
            """, (room_ids, check_out, check_in))
            taken = [r["roomnumber"] for r in cur.fetchall()]
            if taken:
                raise ValueError("Already booked for those dates: room " + ", ".join(taken))

            cur.execute("""
                INSERT INTO Booking (CustomerID, StaffID, BookingDate, CheckInDate, CheckOutDate, Status)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING BookingID
            """, (customer_id, staff_id, date.today(), check_in, check_out, status))
            booking_id = cur.fetchone()["bookingid"]

            for room_id in room_ids:
                cur.execute("""
                    INSERT INTO Reserves (BookingID, RoomID, NightlyRate)
                    SELECT %s, RoomID, PricePerNight FROM Room WHERE RoomID = %s
                """, (booking_id, room_id))
        return booking_id
    finally:
        conn.close()


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        staff = query("SELECT * FROM Staff WHERE Email = %s",
                      (request.form["email"].strip().lower(),), one=True)
        if staff and check_password_hash(staff["passwordhash"], request.form["password"]):
            session.clear()
            session["staff_id"] = staff["staffid"]
            session["staff_name"] = staff["name"]
            session["staff_role"] = staff["role"]
            return redirect(url_for("dashboard"))
        flash("Wrong email or password.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
@login_required
def dashboard():
    stats = query("""
        SELECT
            (SELECT COUNT(*) FROM Room WHERE Status = 'Available') AS available_rooms,
            (SELECT COUNT(*) FROM Room) AS total_rooms,
            (SELECT COUNT(*) FROM Booking WHERE Status IN ('Pending', 'Confirmed')) AS active_bookings,
            (SELECT COUNT(*) FROM Customer) AS customers,
            (SELECT COALESCE(SUM(Amount), 0) FROM Payment WHERE PaymentStatus = 'Paid') AS revenue,
            (SELECT ROUND(AVG(Rating), 1) FROM Review) AS avg_rating
    """, one=True)
    upcoming = query("""
        SELECT b.BookingID, c.Name, b.CheckInDate, b.CheckOutDate, b.Status,
               STRING_AGG(r.RoomNumber, ', ' ORDER BY r.RoomNumber) AS rooms
        FROM Booking b
        JOIN Customer c ON c.CustomerID = b.CustomerID
        JOIN Reserves rs ON rs.BookingID = b.BookingID
        JOIN Room r ON r.RoomID = rs.RoomID
        WHERE b.Status IN ('Pending', 'Confirmed')
        GROUP BY b.BookingID, c.Name
        ORDER BY b.CheckInDate
        LIMIT 5
    """)
    return render_template("dashboard.html", stats=stats, upcoming=upcoming)


@app.route("/rooms")
@login_required
def rooms():
    room_type = request.args.get("type", "")
    status = request.args.get("status", "")
    rows = query("""
        SELECT r.*, ROUND(AVG(v.Rating), 1) AS avg_rating, COUNT(v.ReviewID) AS review_count
        FROM Room r
        LEFT JOIN Review v ON v.RoomID = r.RoomID
        WHERE (%s = '' OR r.RoomType = %s)
          AND (%s = '' OR r.Status = %s)
        GROUP BY r.RoomID
        ORDER BY r.RoomNumber
    """, (room_type, room_type, status, status))
    types = [t["roomtype"] for t in query("SELECT DISTINCT RoomType FROM Room ORDER BY RoomType")]
    return render_template("rooms.html", rooms=rows, types=types, statuses=ROOM_STATUSES,
                           selected_type=room_type, selected_status=status)


@app.route("/rooms/<int:room_id>/status", methods=["POST"])
@login_required
def update_room_status(room_id):
    new_status = request.form["status"]
    if new_status not in ROOM_STATUSES:
        flash("Invalid status.", "error")
    else:
        execute("UPDATE Room SET Status = %s WHERE RoomID = %s", (new_status, room_id))
        flash(f"Room status updated to {new_status}.", "success")
    return redirect(url_for("rooms"))


@app.route("/customers")
@login_required
def customers():
    search = request.args.get("q", "").strip()
    rows = query("""
        SELECT c.CustomerID, c.Name, c.Email, c.Phone, COUNT(b.BookingID) AS bookings
        FROM Customer c
        LEFT JOIN Booking b ON b.CustomerID = c.CustomerID
        WHERE c.Name ILIKE %s OR c.Email ILIKE %s
        GROUP BY c.CustomerID
        ORDER BY c.CustomerID
    """, (f"%{search}%", f"%{search}%"))
    return render_template("customers.html", customers=rows, search=search)


@app.route("/customers/add", methods=["POST"])
@login_required
def add_customer():
    try:
        execute("""
            INSERT INTO Customer (Name, Email, Phone, PasswordHash)
            VALUES (%s, %s, %s, %s)
        """, (request.form["name"].strip(), request.form["email"].strip().lower(),
              request.form.get("phone", "").strip() or None,
              generate_password_hash(os.urandom(8).hex())))
        flash("Customer added.", "success")
    except psycopg2.Error as e:
        flash(friendly_error(e), "error")
    return redirect(url_for("customers"))


@app.route("/customers/<int:customer_id>/edit", methods=["POST"])
@login_required
def edit_customer(customer_id):
    try:
        execute("UPDATE Customer SET Name = %s, Email = %s, Phone = %s WHERE CustomerID = %s",
                (request.form["name"].strip(), request.form["email"].strip().lower(),
                 request.form.get("phone", "").strip() or None, customer_id))
        flash("Customer updated.", "success")
    except psycopg2.Error as e:
        flash(friendly_error(e), "error")
    return redirect(url_for("customers"))


@app.route("/customers/<int:customer_id>/delete", methods=["POST"])
@login_required
def delete_customer(customer_id):
    try:
        execute("DELETE FROM Customer WHERE CustomerID = %s", (customer_id,))
        flash("Customer deleted.", "success")
    except psycopg2.Error as e:
        flash(friendly_error(e), "error")
    return redirect(url_for("customers"))


@app.route("/bookings")
@login_required
def bookings():
    status = request.args.get("status", "")
    rows = query("""
        SELECT b.BookingID, c.Name AS customer, s.Name AS staff, b.BookingDate,
               b.CheckInDate, b.CheckOutDate, b.Status,
               STRING_AGG(r.RoomNumber, ', ' ORDER BY r.RoomNumber) AS rooms,
               t.TotalAmount, p.PaymentStatus
        FROM Booking b
        JOIN Customer c ON c.CustomerID = b.CustomerID
        LEFT JOIN Staff s ON s.StaffID = b.StaffID
        LEFT JOIN Reserves rs ON rs.BookingID = b.BookingID
        LEFT JOIN Room r ON r.RoomID = rs.RoomID
        LEFT JOIN BookingTotal t ON t.BookingID = b.BookingID
        LEFT JOIN Payment p ON p.BookingID = b.BookingID
        WHERE (%s = '' OR b.Status = %s)
        GROUP BY b.BookingID, c.Name, s.Name, t.TotalAmount, p.PaymentStatus
        ORDER BY b.CheckInDate DESC
    """, (status, status))
    return render_template("bookings.html", bookings=rows, statuses=BOOKING_STATUSES,
                           selected_status=status, methods=PAYMENT_METHODS)


@app.route("/bookings/new", methods=["GET", "POST"])
@login_required
def new_booking():
    if request.method == "POST":
        customer_id = request.form["customer_id"]
        check_in = request.form["check_in"]
        check_out = request.form["check_out"]
        room_ids = request.form.getlist("room_ids")

        if not room_ids:
            flash("Pick at least one room.", "error")
            return redirect(url_for("new_booking"))
        if check_out <= check_in:
            flash("Check-out has to be after check-in.", "error")
            return redirect(url_for("new_booking"))

        try:
            booking_id = create_booking(customer_id, session["staff_id"], check_in, check_out,
                                        room_ids, "Confirmed")
            flash(f"Booking #{booking_id} created.", "success")
            return redirect(url_for("bookings"))
        except ValueError as e:
            flash(str(e), "error")
        except psycopg2.Error as e:
            flash(friendly_error(e), "error")
        return redirect(url_for("new_booking"))

    customer_list = query("SELECT CustomerID, Name, Email FROM Customer ORDER BY Name")
    room_list = query("SELECT * FROM Room WHERE Status = 'Available' ORDER BY RoomNumber")
    return render_template("new_booking.html", customers=customer_list, rooms=room_list)


@app.route("/bookings/<int:booking_id>/status", methods=["POST"])
@login_required
def update_booking_status(booking_id):
    new_status = request.form["status"]
    if new_status not in BOOKING_STATUSES:
        flash("Invalid status.", "error")
        return redirect(url_for("bookings"))
    conn = get_connection()
    with conn, conn.cursor() as cur:
        cur.execute("UPDATE Booking SET Status = %s WHERE BookingID = %s", (new_status, booking_id))
        if new_status == "Cancelled":
            cur.execute("""
                UPDATE Payment SET PaymentStatus = 'Refunded'
                WHERE BookingID = %s AND PaymentStatus = 'Paid'
            """, (booking_id,))
    conn.close()
    flash(f"Booking #{booking_id} set to {new_status}.", "success")
    return redirect(url_for("bookings"))


@app.route("/bookings/<int:booking_id>/pay", methods=["POST"])
@login_required
def pay_booking(booking_id):
    try:
        execute("""
            INSERT INTO Payment (BookingID, Amount, PaymentDate, PaymentMethod, PaymentStatus)
            SELECT BookingID, TotalAmount, CURRENT_DATE, %s, 'Paid'
            FROM BookingTotal WHERE BookingID = %s
        """, (request.form["method"], booking_id))
        flash(f"Payment recorded for booking #{booking_id}.", "success")
    except psycopg2.Error as e:
        flash(friendly_error(e), "error")
    return redirect(url_for("bookings"))


@app.route("/bookings/<int:booking_id>/delete", methods=["POST"])
@login_required
def delete_booking(booking_id):
    conn = get_connection()
    with conn, conn.cursor() as cur:
        cur.execute("DELETE FROM Payment WHERE BookingID = %s", (booking_id,))
        cur.execute("DELETE FROM Reserves WHERE BookingID = %s", (booking_id,))
        cur.execute("DELETE FROM Booking WHERE BookingID = %s", (booking_id,))
    conn.close()
    flash(f"Booking #{booking_id} deleted.", "success")
    return redirect(url_for("bookings"))


@app.route("/reviews")
@login_required
def reviews():
    rows = query("""
        SELECT v.ReviewID, c.Name AS customer, r.RoomNumber, v.Rating, v.Comment, v.ReviewDate
        FROM Review v
        JOIN Customer c ON c.CustomerID = v.CustomerID
        JOIN Room r ON r.RoomID = v.RoomID
        ORDER BY v.ReviewDate DESC
    """)
    customer_list = query("SELECT CustomerID, Name FROM Customer ORDER BY Name")
    room_list = query("SELECT RoomID, RoomNumber FROM Room ORDER BY RoomNumber")
    return render_template("reviews.html", reviews=rows, customers=customer_list, rooms=room_list)


@app.route("/reviews/add", methods=["POST"])
@login_required
def add_review():
    try:
        execute("""
            INSERT INTO Review (CustomerID, RoomID, Rating, Comment, ReviewDate)
            VALUES (%s, %s, %s, %s, CURRENT_DATE)
        """, (request.form["customer_id"], request.form["room_id"],
              request.form["rating"], request.form.get("comment", "").strip() or None))
        flash("Review added.", "success")
    except psycopg2.Error as e:
        flash(friendly_error(e), "error")
    return redirect(url_for("reviews"))


@app.route("/reviews/<int:review_id>/delete", methods=["POST"])
@login_required
def delete_review(review_id):
    execute("DELETE FROM Review WHERE ReviewID = %s", (review_id,))
    flash("Review deleted.", "success")
    return redirect(url_for("reviews"))


def guest_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "customer_id" not in session:
            return redirect(url_for("guest_login"))
        return view(*args, **kwargs)
    return wrapped


@app.route("/guest/login", methods=["GET", "POST"])
def guest_login():
    if request.method == "POST":
        customer = query("SELECT * FROM Customer WHERE Email = %s",
                         (request.form["email"].strip().lower(),), one=True)
        if customer and customer["passwordhash"].startswith(("scrypt:", "pbkdf2:")) \
                and check_password_hash(customer["passwordhash"], request.form["password"]):
            session.clear()
            session["customer_id"] = customer["customerid"]
            session["customer_name"] = customer["name"]
            return redirect(url_for("guest_home"))
        flash("Wrong email or password.", "error")
    return render_template("guest_login.html")


@app.route("/guest/signup", methods=["GET", "POST"])
def guest_signup():
    if request.method == "POST":
        if len(request.form["password"]) < 6:
            flash("Password must be at least 6 characters.", "error")
            return render_template("guest_signup.html")
        try:
            customer = query("""
                INSERT INTO Customer (Name, Email, Phone, PasswordHash)
                VALUES (%s, %s, %s, %s)
                RETURNING CustomerID, Name
            """, (request.form["name"].strip(), request.form["email"].strip().lower(),
                  request.form.get("phone", "").strip() or None,
                  generate_password_hash(request.form["password"])), one=True)
            session.clear()
            session["customer_id"] = customer["customerid"]
            session["customer_name"] = customer["name"]
            flash("Account created. Welcome!", "success")
            return redirect(url_for("guest_home"))
        except psycopg2.Error as e:
            flash(friendly_error(e), "error")
    return render_template("guest_signup.html")


@app.route("/guest/logout")
def guest_logout():
    session.clear()
    return redirect(url_for("guest_login"))


@app.route("/guest")
@guest_required
def guest_home():
    my_bookings = query("""
        SELECT b.BookingID, b.CheckInDate, b.CheckOutDate, b.Status,
               STRING_AGG(r.RoomNumber || ' (' || r.RoomType || ')', ', ' ORDER BY r.RoomNumber) AS rooms,
               t.TotalAmount, p.PaymentStatus
        FROM Booking b
        LEFT JOIN Reserves rs ON rs.BookingID = b.BookingID
        LEFT JOIN Room r ON r.RoomID = rs.RoomID
        LEFT JOIN BookingTotal t ON t.BookingID = b.BookingID
        LEFT JOIN Payment p ON p.BookingID = b.BookingID
        WHERE b.CustomerID = %s
        GROUP BY b.BookingID, t.TotalAmount, p.PaymentStatus
        ORDER BY b.CheckInDate DESC
    """, (session["customer_id"],))
    return render_template("guest_home.html", bookings=my_bookings, methods=PAYMENT_METHODS)


@app.route("/guest/book", methods=["GET", "POST"])
@guest_required
def guest_book():
    check_in = request.values.get("check_in", "")
    check_out = request.values.get("check_out", "")

    if request.method == "POST":
        room_ids = request.form.getlist("room_ids")
        if not room_ids:
            flash("Pick at least one room.", "error")
        elif not check_in or not check_out or check_out <= check_in:
            flash("Check-out has to be after check-in.", "error")
        else:
            try:
                booking_id = create_booking(session["customer_id"], None, check_in, check_out,
                                            room_ids, "Pending")
                flash(f"Booking #{booking_id} requested. The front desk will confirm it.", "success")
                return redirect(url_for("guest_home"))
            except ValueError as e:
                flash(str(e), "error")
            except psycopg2.Error as e:
                flash(friendly_error(e), "error")

    available = []
    if check_in and check_out:
        if check_out <= check_in:
            flash("Check-out has to be after check-in.", "error")
        elif check_in < date.today().isoformat():
            flash("Check-in can't be in the past.", "error")
        else:
            available = query("""
                SELECT r.*, (%s::date - %s::date) * r.PricePerNight AS stay_price,
                       ROUND(AVG(v.Rating), 1) AS avg_rating
                FROM Room r
                LEFT JOIN Review v ON v.RoomID = r.RoomID
                WHERE r.Status = 'Available'
                  AND r.RoomID NOT IN (
                      SELECT rs.RoomID
                      FROM Reserves rs
                      JOIN Booking b ON b.BookingID = rs.BookingID
                      WHERE b.Status <> 'Cancelled'
                        AND b.CheckInDate < %s
                        AND b.CheckOutDate > %s)
                GROUP BY r.RoomID
                ORDER BY r.PricePerNight
            """, (check_out, check_in, check_out, check_in))
    return render_template("guest_book.html", rooms=available, check_in=check_in,
                           check_out=check_out, today=date.today().isoformat())


@app.route("/guest/bookings/<int:booking_id>/cancel", methods=["POST"])
@guest_required
def guest_cancel(booking_id):
    conn = get_connection()
    with conn, conn.cursor() as cur:
        cur.execute("""
            UPDATE Booking SET Status = 'Cancelled'
            WHERE BookingID = %s AND CustomerID = %s AND Status IN ('Pending', 'Confirmed')
        """, (booking_id, session["customer_id"]))
        changed = cur.rowcount
        if changed:
            cur.execute("""
                UPDATE Payment SET PaymentStatus = 'Refunded'
                WHERE BookingID = %s AND PaymentStatus = 'Paid'
            """, (booking_id,))
    conn.close()
    if changed:
        flash(f"Booking #{booking_id} cancelled.", "success")
    else:
        flash("That booking can't be cancelled.", "error")
    return redirect(url_for("guest_home"))


@app.route("/guest/bookings/<int:booking_id>/pay", methods=["POST"])
@guest_required
def guest_pay(booking_id):
    try:
        count = execute("""
            INSERT INTO Payment (BookingID, Amount, PaymentDate, PaymentMethod, PaymentStatus)
            SELECT t.BookingID, t.TotalAmount, CURRENT_DATE, %s, 'Paid'
            FROM BookingTotal t
            JOIN Booking b ON b.BookingID = t.BookingID
            WHERE t.BookingID = %s AND b.CustomerID = %s AND b.Status <> 'Cancelled'
        """, (request.form["method"], booking_id, session["customer_id"]))
        if count:
            flash(f"Payment received for booking #{booking_id}.", "success")
        else:
            flash("That booking can't be paid.", "error")
    except psycopg2.Error as e:
        flash(friendly_error(e), "error")
    return redirect(url_for("guest_home"))


@app.route("/guest/reviews", methods=["GET", "POST"])
@guest_required
def guest_reviews():
    stayed_rooms = query("""
        SELECT DISTINCT r.RoomID, r.RoomNumber, r.RoomType
        FROM Booking b
        JOIN Reserves rs ON rs.BookingID = b.BookingID
        JOIN Room r ON r.RoomID = rs.RoomID
        WHERE b.CustomerID = %s AND b.Status = 'Completed'
        ORDER BY r.RoomNumber
    """, (session["customer_id"],))

    if request.method == "POST":
        if int(request.form["room_id"]) not in [r["roomid"] for r in stayed_rooms]:
            flash("You can only review rooms from completed stays.", "error")
        else:
            try:
                execute("""
                    INSERT INTO Review (CustomerID, RoomID, Rating, Comment, ReviewDate)
                    VALUES (%s, %s, %s, %s, CURRENT_DATE)
                """, (session["customer_id"], request.form["room_id"], request.form["rating"],
                      request.form.get("comment", "").strip() or None))
                flash("Thanks for your review!", "success")
            except psycopg2.Error as e:
                flash(friendly_error(e), "error")
        return redirect(url_for("guest_reviews"))

    my_reviews = query("""
        SELECT v.ReviewID, r.RoomNumber, r.RoomType, v.Rating, v.Comment, v.ReviewDate
        FROM Review v
        JOIN Room r ON r.RoomID = v.RoomID
        WHERE v.CustomerID = %s
        ORDER BY v.ReviewDate DESC
    """, (session["customer_id"],))
    return render_template("guest_reviews.html", rooms=stayed_rooms, reviews=my_reviews)


@app.route("/guest/reviews/<int:review_id>/delete", methods=["POST"])
@guest_required
def guest_delete_review(review_id):
    execute("DELETE FROM Review WHERE ReviewID = %s AND CustomerID = %s",
            (review_id, session["customer_id"]))
    flash("Review deleted.", "success")
    return redirect(url_for("guest_reviews"))


if __name__ == "__main__":
    if not os.environ.get("DB_PASSWORD"):
        import getpass
        os.environ["DB_PASSWORD"] = getpass.getpass("PostgreSQL password: ")
    app.run(debug=True)