import getpass
import os
import sys

import psycopg2

HOST = os.environ.get("DB_HOST", "localhost")
PORT = os.environ.get("DB_PORT", "5432")
USER = os.environ.get("DB_USER", "postgres")
DB_NAME = os.environ.get("DB_NAME", "hotel_booking")


def run_file(conn, filename):
    folder = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(folder, filename), encoding="utf-8") as f:
        sql = f.read()
    with conn.cursor() as cur:
        cur.execute(sql)
    print(f"  Ran {filename}")


def main():
    password = os.environ.get("DB_PASSWORD") or getpass.getpass("PostgreSQL password: ")

    try:
        conn = psycopg2.connect(host=HOST, port=PORT, user=USER, password=password, dbname="postgres")
    except psycopg2.OperationalError as e:
        print("Could not connect to PostgreSQL. Is it running, and is the password right?")
        print(str(e).strip())
        sys.exit(1)

    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DB_NAME,))
        if cur.fetchone():
            print(f"Database '{DB_NAME}' already exists.")
        else:
            cur.execute(f'CREATE DATABASE "{DB_NAME}"')
            print(f"Created database '{DB_NAME}'.")
    conn.close()

    conn = psycopg2.connect(host=HOST, port=PORT, user=USER, password=password, dbname=DB_NAME)
    conn.autocommit = True
    print("Building tables and loading sample data...")
    run_file(conn, "schema.sql")
    run_file(conn, "seed.sql")
    conn.close()
    print("Done! Now run:  python app.py")


if __name__ == "__main__":
    main()
