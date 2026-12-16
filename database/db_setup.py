
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "company.db"

def create_database():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        email TEXT,
        city TEXT,
        signup_date DATE
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        product TEXT,
        amount REAL,
        order_date DATE,
        FOREIGN KEY(user_id) REFERENCES users(id)
    )
    """)

    cursor.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] == 0:
        users = [
            ("Amit", "amit@gmail.com", "Pune", "2026-12-01"),
            ("Priya", "priya@gmail.com", "Mumbai", "2026-12-03"),
            ("Rahul", "rahul@gmail.com", "Nagpur", "2026-12-05"),
            ("Sneha", "sneha@gmail.com", "Pune", "2026-12-10"),
            ("Karan", "karan@gmail.com", "Mumbai", "2026-12-12")
        ]

        cursor.executemany(
            "INSERT INTO users (name,email,city,signup_date) VALUES (?,?,?,?)",
            users
        )

    cursor.execute("SELECT COUNT(*) FROM orders")
    if cursor.fetchone()[0] == 0:
        orders = [
            (1, "Laptop", 55000, "2026-12-02"),
            (2, "Mobile", 25000, "2026-12-04"),
            (3, "Headphones", 3000, "2026-12-06"),
            (4, "Laptop", 60000, "2026-12-11"),
            (5, "Mobile", 22000, "2026-12-13"),
            (1, "Keyboard", 2000, "2026-12-14")
        ]

        cursor.executemany(
            "INSERT INTO orders (user_id,product,amount,order_date) VALUES (?,?,?,?)",
            orders
        )

    conn.commit()
    conn.close()
    print("Database created successfully!")

if __name__ == "__main__":
    create_database()
