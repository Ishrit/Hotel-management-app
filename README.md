# Hotel Booking Management System

This is our hotel booking app for CSE 412. It has two sides:
- **Staff side:** hotel workers manage rooms, customers, bookings, payments and reviews.
- **Guest side:** customers can sign up, book rooms, pay, cancel and leave reviews.

Built with Python (Flask), PostgreSQL and HTML/CSS.

---

## What you need first

1. **PostgreSQL**: download it from https://www.postgresql.org/download/ and install it.
   When it asks you to make a password for the `postgres` user, write it down. You'll need it.
2. **Python 3**: download it from https://www.python.org/downloads/ and install it.
   On Windows, check the box that says **"Add Python to PATH"** during the install.

---

## First time setup (only do this once)

1. **Download this project.**
2. **Open a terminal inside the project folder.**
3. **Install the Python packages the app needs.** 

Copy and paste this and press Enter:
   ```
   python -m pip install -r requirements.txt
   ```

4. **Build the database.** This creates the `hotel_booking` database, makes all the tables, and adds the sample data.
   ```
   python setup_db.py
   ```
   It will ask for your PostgreSQL password. Type it and press Enter.
---

## Running the app (do this every time)

1. Open a terminal in the project folder.

2. Start the app:
   ```
   python app.py
   ```

3. It will ask for your PostgreSQL password. Type it and press Enter.

4. Open your browser and go to: **http://127.0.0.1:5000**

5. Log in with one of the accounts below.
---

## Logins

**Staff side:** http://127.0.0.1:5000/login
The password is `hotel412` for all of them.
- `ishrit.dhaliwal@hotel.example.com` (Front Desk Agent)
- `bala.ravipal@hotel.example.com` (Front Desk Agent)
- `brandon.bello@hotel.example.com` (Hotel Manager)

**Guest side:** http://127.0.0.1:5000/guest/login
- `surya.erramilli@example.com`, password `hotel412`
- Or click **Create an account** to make your own guest account.

Note: `hotel412` is the password for logging into the app. It is NOT your PostgreSQL password.

---

## Starting over with fresh data

If you want to go back to the original sample data, stop the app (`Ctrl + C`) and run the setup again:
```
python setup_db.py
```
(Mac: `python3 setup_db.py`)

Heads up: this deletes everything you added in the app and puts the original data back.

---

## Project files

| File | What it does |
| --- | --- |
| `app.py` | The main app. All the pages and database queries. |
| `db.py` | Connects to the database. |
| `setup_db.py` | Builds the database (runs `schema.sql` and `seed.sql`). |
| `schema.sql` | Creates the 7 tables and the BookingTotal view. |
| `seed.sql` | Sample data: customers, rooms, staff, bookings, payments, reviews. |
| `requirements.txt` | Python packages the app needs. |
| `templates/` | The HTML pages. |

---

## References

- PostgreSQL Documentation: https://www.postgresql.org/docs/
- Flask Documentation: https://flask.palletsprojects.com/
- Jinja (HTML templates) Documentation: https://jinja.palletsprojects.com/
- Psycopg2 (Python to PostgreSQL) Documentation: https://www.psycopg.org/docs/
- Werkzeug Password Hashing: https://werkzeug.palletsprojects.com/en/stable/utils/#module-werkzeug.security
- Python Documentation: https://docs.python.org/3/
